from pathlib import Path

import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime


ALLOWED_SUFFIXES = {".pdf", ".dxf", ".dwg", ".step", ".stp", ".jpg", ".jpeg", ".png", ".xlsx", ".docx", ".zip"}


class ActforceDrawing(Document):
    def before_validate(self):
        part = frappe.db.get_value("Actforce Enquiry Part", self.enquiry_part, ["parent", "part_number"], as_dict=True)
        if not part or part.parent != self.enquiry:
            frappe.throw("Select a part from the chosen enquiry")
        self.customer = frappe.db.get_value("Actforce Enquiry", self.enquiry, "customer")
        self.part_number = part.part_number
        if self.is_new():
            self.uploaded_at = now_datetime()
            self.uploaded_by = frappe.session.user
        if self.file_url and not self.is_current and not frappe.db.exists(
            "Actforce Drawing", {"enquiry": self.enquiry, "enquiry_part": self.enquiry_part,
                                 "drawing_number": self.drawing_number, "is_current": 1}
        ):
            self.is_current = 1

    def validate(self):
        if not self.drawing_number or not self.revision:
            frappe.throw("Drawing number and revision are required")
        duplicate = frappe.db.get_value(
            "Actforce Drawing",
            {"enquiry_part": self.enquiry_part, "drawing_number": self.drawing_number, "revision": self.revision},
            "name",
        )
        if duplicate and duplicate != self.name:
            frappe.throw("This part, drawing number and revision already exist")
        old = self.get_doc_before_save()
        if old:
            for key in ("enquiry", "enquiry_part", "drawing_number", "revision"):
                if self.get(key) != old.get(key):
                    frappe.throw("Drawing identity cannot be changed; create a new revision")
            if old.file_url and self.file_url != old.file_url:
                frappe.throw("Existing drawing file cannot be replaced; create a new revision")
        if self.is_current and not self.file_url:
            frappe.throw("Upload a private file before marking a drawing revision current")
        if self.file_url:
            if not self.file_url.startswith("/private/files/"):
                frappe.throw("Customer drawings must be private attachments")
            file = frappe.db.get_value("File", {"file_url": self.file_url},
                                       ["name", "file_name", "is_private", "attached_to_doctype", "attached_to_name"], as_dict=True)
            if not file or not file.is_private:
                frappe.throw("A private File record is required")
            if Path(file.file_name).suffix.lower() not in ALLOWED_SUFFIXES:
                frappe.throw("Unsupported drawing/document file type")
            if file.attached_to_doctype and (
                file.attached_to_doctype != self.doctype or file.attached_to_name not in (self.name, "new-actforce-drawing")
            ):
                frappe.throw("The file must be attached to this drawing")

    def on_update(self):
        if not self.file_url or not self.is_current:
            return
        older = frappe.db.get_all(
            "Actforce Drawing", filters={"enquiry_part": self.enquiry_part,
                                          "drawing_number": self.drawing_number,
                                          "is_current": 1, "name": ["!=", self.name]}, pluck="name"
        )
        for name in older:
            frappe.db.set_value("Actforce Drawing", name, "is_current", 0, update_modified=False)
        part = frappe.db.get_value("Actforce Enquiry Part", self.enquiry_part, "drawing_number")
        if not part or part == self.drawing_number:
            frappe.db.set_value("Actforce Enquiry Part", self.enquiry_part,
                                {"drawing_number": self.drawing_number, "drawing_revision": self.revision},
                                update_modified=False)
        submitted = frappe.db.sql(
            """select distinct q.name from `tabQuotation` q
               join `tabQuotation Item` qi on qi.parent = q.name
               where q.docstatus = 1 and q.actforce_enquiry = %s
                 and qi.actforce_enquiry_part = %s and qi.actforce_drawing_number = %s
                 and qi.actforce_drawing != %s""",
            (self.enquiry, self.enquiry_part, self.drawing_number, self.name),
            as_list=True,
        )
        for (quote_name,) in submitted:
            frappe.db.set_value("Quotation", quote_name, "actforce_drawing_review_required", 1,
                                update_modified=False)

    def on_trash(self):
        if self.file_url or frappe.db.exists("Quotation Item", {"actforce_drawing": self.name}):
            frappe.throw("Drawing history cannot be deleted after a file or quotation is linked")
