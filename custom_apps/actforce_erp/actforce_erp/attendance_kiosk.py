"""Shared-device attendance, with server-side PIN, face-template and site checks."""

import base64
import hashlib
import hmac
import io
import json
import math
import secrets

import frappe
from frappe import _
from frappe.utils import now_datetime
from PIL import Image

from hrms.hr.utils import get_distance_between_coordinates


KIOSK_ROLE = "Actforce Kiosk Operator"
MANAGER_ROLES = {"System Manager", "HR Manager"}
COMPANY = "Actforce Engineers Pvt Ltd"
MAX_PHOTO_BYTES = 700_000
FACE_DISTANCE_LIMIT = 0.5


def _manager():
    if frappe.session.user == "Guest" or not MANAGER_ROLES.intersection(frappe.get_roles()):
        frappe.throw(_("HR Manager access is required."), frappe.PermissionError)


def _kiosk(name):
    if frappe.session.user == "Guest":
        frappe.throw(_("Please sign in to the kiosk."), frappe.PermissionError)
    doc = frappe.get_doc("Actforce Attendance Kiosk", name)
    if not doc.enabled or doc.kiosk_user != frappe.session.user or KIOSK_ROLE not in frappe.get_roles():
        frappe.throw(_("This account cannot use the selected kiosk."), frappe.PermissionError)
    if not frappe.db.get_single_value("HR Settings", "allow_geolocation_tracking"):
        frappe.throw(_("HR geolocation tracking must be enabled before kiosk use."))
    return doc


def _employee(employee):
    doc = frappe.get_doc("Employee", employee)
    if doc.company != COMPANY or doc.status != "Active":
        frappe.throw(_("Employee is not active in Actforce."))
    return doc


def _descriptor(value):
    try:
        if isinstance(value, str) and len(value) > 12_000:
            raise ValueError
        data = json.loads(value) if isinstance(value, str) else value
        if len(data) != 128:
            raise ValueError
        result = [float(item) for item in data]
        if not all(math.isfinite(item) and -10 <= item <= 10 for item in result):
            raise ValueError
        return result
    except (ValueError, TypeError, OverflowError):
        frappe.throw(_("A valid 128-value face template is required."))


def _photo(value):
    if (not isinstance(value, str) or len(value) > 1_000_000
            or not value.startswith("data:image/jpeg;base64,")):
        frappe.throw(_("A live JPEG camera image is required."))
    try:
        content = base64.b64decode(value.split(",", 1)[1], validate=True)
        if len(content) > MAX_PHOTO_BYTES or len(content) < 3_000:
            raise ValueError
        with Image.open(io.BytesIO(content)) as image:
            if (image.format != "JPEG" or not 240 <= image.width <= 1600
                    or not 240 <= image.height <= 1600):
                raise ValueError
            image.verify()
        return content
    except (ValueError, OSError, base64.binascii.Error):
        frappe.throw(_("The camera image is invalid or too large."))


@frappe.whitelist()
def get_kiosk_status(kiosk):
    doc = _kiosk(kiosk)
    location = frappe.get_doc("Shift Location", doc.shift_location)
    return {"kiosk": doc.name, "worksite": location.name,
            "radius_meters": location.checkin_radius,
            "maximum_accuracy_meters": doc.maximum_accuracy_meters}


@frappe.whitelist(methods=["POST"])
def set_employee_pin(employee, pin):
    _manager()
    if not isinstance(pin, str) or not pin.isascii() or not pin.isdigit() or len(pin) != 6:
        frappe.throw(_("Use a six-digit numeric PIN."))
    _employee(employee)
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, 250_000)
    frappe.db.set_value("Employee", employee, "actforce_kiosk_pin_hash", salt.hex() + ":" + digest.hex())
    return {"employee": employee, "pin_configured": True}


@frappe.whitelist(methods=["POST"])
def enroll_employee_face(employee, descriptor, photo):
    _manager()
    _employee(employee)
    face = _descriptor(descriptor)
    image = _photo(photo)
    frappe.db.set_value("Employee", employee, "actforce_face_descriptor", json.dumps(face))
    from frappe.utils.file_manager import save_file

    save_file(f"{employee}-enrolment.jpg", image, "Employee", employee, is_private=1)
    return {"employee": employee, "face_configured": True}


@frappe.whitelist(methods=["POST"])
def record_punch(kiosk, employee, pin, log_type, latitude, longitude, accuracy, descriptor, photo):
    doc = _kiosk(kiosk)
    if log_type not in ("IN", "OUT"):
        frappe.throw(_("Choose Check In or Check Out."))
    if not isinstance(pin, str) or len(pin) != 6 or not pin.isascii() or not pin.isdigit():
        frappe.throw(_("PIN or employee ID is incorrect."))
    person = _employee(employee)
    attempt_key = f"actforce-kiosk-fail:{doc.name}:{employee}"
    failed = int(frappe.cache().get_value(attempt_key, expires=True) or 0)
    if failed >= 5:
        frappe.throw(_("Too many failed attempts. Ask HR to unlock this employee after 15 minutes."))
    if not person.actforce_kiosk_pin_hash or not person.actforce_face_descriptor:
        frappe.throw(_("Ask HR to set your PIN and enrol your face first."))
    try:
        salt_hex, digest_hex = person.actforce_kiosk_pin_hash.split(":", 1)
        digest = hashlib.pbkdf2_hmac("sha256", str(pin).encode(), bytes.fromhex(salt_hex), 250_000)
        valid_pin = hmac.compare_digest(digest, bytes.fromhex(digest_hex))
    except (ValueError, TypeError):
        valid_pin = False
    if not valid_pin:
        frappe.cache().set_value(attempt_key, failed + 1, expires_in_sec=900)
        frappe.throw(_("PIN or employee ID is incorrect."))

    reference, sample = _descriptor(person.actforce_face_descriptor), _descriptor(descriptor)
    distance = math.sqrt(sum((a - b) ** 2 for a, b in zip(reference, sample)))
    if distance > FACE_DISTANCE_LIMIT:
        frappe.cache().set_value(attempt_key, failed + 1, expires_in_sec=900)
        frappe.throw(_("Face did not match the enrolled employee. Ask HR for help."))

    try:
        lat, lon, gps_accuracy = float(latitude), float(longitude), float(accuracy)
    except (ValueError, TypeError):
        frappe.throw(_("A current GPS position is required."))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180 and 0 <= gps_accuracy <= doc.maximum_accuracy_meters):
        frappe.throw(_("GPS accuracy is too low. Move near a window and retry."))
    location = frappe.get_doc("Shift Location", doc.shift_location)
    if not location.checkin_radius or not location.latitude or not location.longitude:
        frappe.throw(_("The kiosk worksite is not configured."))
    distance_m = get_distance_between_coordinates(location.latitude, location.longitude, lat, lon)
    if distance_m > location.checkin_radius:
        frappe.throw(_("This phone is outside the {0} m worksite radius.").format(location.checkin_radius))

    image = _photo(photo)
    latest = frappe.get_all("Employee Checkin", filters={"employee": employee},
                            fields=["log_type", "time"], order_by="time desc", limit=1)
    if latest and latest[0].log_type == log_type:
        frappe.throw(_("The last punch was already {0}." ).format(log_type))

    checkin = frappe.get_doc({"doctype": "Employee Checkin", "employee": employee,
                              "log_type": log_type, "time": now_datetime(),
                              "latitude": lat, "longitude": lon,
                              "device_id": doc.name}).insert(ignore_permissions=True)
    from frappe.utils.file_manager import save_file

    saved = save_file(f"{checkin.name}-{log_type.lower()}.jpg", image,
                      "Employee Checkin", checkin.name, is_private=1)
    frappe.cache().delete_value(attempt_key)
    return {"name": checkin.name, "employee_name": person.employee_name,
            "log_type": log_type, "time": str(checkin.time),
            "worksite": location.name, "photo": saved.name}
