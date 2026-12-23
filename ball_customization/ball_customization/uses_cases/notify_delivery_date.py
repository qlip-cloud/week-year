import frappe
from frappe import _
from frappe.utils.background_jobs import get_jobs
from ball_customization.ball_customization.uses_cases.gp_service_ball import send_sales_order_for_delivery_date


@frappe.whitelist()
def notify_delivery_date(company=None):
    # Se deshabilita hasta que se ajuste el código para evitar vulnerabilidad en caso de necesitarse activar
    frappe.throw(_("This process is temporarily disabled."))

    # 1. Validación estricta de tipo y existencia
    if not company or not isinstance(company, str):
        frappe.throw(_("Parámetro 'company' no válido."), frappe.ValidationError)

    # 2. Control de acceso: verifica permisos sobre la compañía y órdenes de venta
    if not frappe.has_permission("Company", ptype="read", doc=company):
        frappe.throw(_("No tiene permisos para operar con esta compañía."), frappe.PermissionError)

    if not frappe.has_permission("Sales Order", ptype="write"):
        frappe.throw(_("No tiene permisos para procesar Órdenes de Venta."), frappe.PermissionError)

    try:
        processing_notify_delivery_date(company)
        return "okay"

    except Exception:
        frappe.log_error(message=frappe.get_traceback(), title="Error en notify_delivery_date")
        return "error"


def processing_notify_delivery_date(company):
    enqueued_method = "ball_customization.ball_customization.uses_cases.notify_delivery_date.get_notify_list"
    jobs = get_jobs() or {}
    site_jobs = jobs.get(frappe.local.site, [])

    if enqueued_method not in site_jobs:
        frappe.enqueue(
            enqueued_method,
            company=company,
            queue="long",
            is_async=True,
            timeout=54000,
        )


def get_notify_list(company):
    # 3. Consulta parametrizada segura contra Inyección SQL
    sql_str = """
        SELECT delivery_date, qp_year_week, name, customer
        FROM `tabSales Order`
        WHERE company = %(company)s
          AND qp_year_week >= '2025-01'
          AND qp_gp_status != 'registered'
        ORDER BY qp_year_week ASC
    """
    so_list = frappe.db.sql(sql_str, {"company": company}, as_dict=True)

    for rec in so_list:
        send_sales_order_for_delivery_date(rec.name)
