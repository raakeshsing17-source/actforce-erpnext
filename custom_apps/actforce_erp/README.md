# Actforce ERP custom app

This Frappe v16 app adds the customer-enquiry, part, drawing-revision, search, and follow-up workflow. It extends standard ERPNext Quotation and Sales Order instead of copying those DocTypes.

The parent project's `compose.local.yml` mounts this directory into the existing bench. On a fresh site using that bench, run `bench --site <site> install-app actforce_erp`. The installation hooks create the two Actforce roles and custom quotation/order fields. The existing `development.localhost` site already has the app installed. Do not reinstall it there.

DocType schemas are committed as JSON under `actforce_erp/actforce_erp/doctype`. `create_schema.py` generates these four definitions if the field specification changes; review its diff before applying schema changes. The report is under `actforce_erp/actforce_erp/report`.

`actforce_erp.integration_demo.run` is a one-time fictional acceptance exercise for a fresh site. `verify_saved_workflow`, `verify_amendment_ui_snapshot`, `verify_roles`, and `verify_restored_original_file` are repeatable checks on a site containing that test enquiry. Test documents and private files belong in site data and backups, never in Git.

License: MIT.
