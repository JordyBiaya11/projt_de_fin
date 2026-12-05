import csv
import io
from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from app.scanner import scan_network
from app import models

bp = Blueprint("main", __name__)

@bp.route("/")
def dashboard():
    stats = models.get_dashboard_stats()
    return render_template("dashboard.html", stats=stats)

@bp.route("/scan", methods=["GET", "POST"])
def scan():
    cidr = None
    results = None
    error = None

    if request.method == "POST":
        cidr = request.form.get("cidr", "").strip() or "192.168.1.0/24"
        try:
            results = scan_network(cidr)
            models.save_scan_results(results)
            flash(f"{len(results)} équipement(s) sauvegardé(s) en base.", "success")
        except ValueError as e:
            error = str(e)
            cidr = request.form.get("cidr")

    return render_template("scan.html", cidr=cidr, results=results, error=error)

@bp.route("/inventory")
def inventory():
    search = request.args.get("search", "").strip()
    devices = models.get_all_devices(search if search else None)
    return render_template("inventory.html", devices=devices, search=search)

@bp.route("/device/<int:device_id>", methods=["GET", "POST"])
def device_detail(device_id):
    device = models.get_device(device_id)
    if not device:
        return redirect(url_for('main.inventory'))

    if request.method == "POST":
        custom_name = request.form.get("custom_name", "").strip()
        device_type = request.form.get("device_type", "Inconnu")
        models.update_device(device_id, custom_name, device_type)
        return redirect(url_for('main.inventory'))

    return render_template("device_detail.html", device=device)

@bp.route("/device/<int:device_id>/delete", methods=["POST"])
def delete_device(device_id):
    models.delete_device(device_id)
    flash("Équipement supprimé de l'inventaire.", "success")
    return redirect(url_for('main.inventory'))

@bp.route("/export")
def export_csv():
    devices = models.get_all_devices()
    
    output = io.StringIO()
    writer = csv.writer(output, delimiter=';')
    
    writer.writerow(['ID', 'Adresse IP', 'Adresse MAC', 'Nom personnalise', 'Type', 'Statut', 'Premiere detection', 'Derniere detection'])
    
    for d in devices:
        writer.writerow([
            d['id'], 
            d['ip'], 
            d['mac'], 
            d['custom_name'], 
            d['device_type'], 
            d['status'], 
            d['first_seen'],
            d['last_seen']
        ])
    
    response = Response(output.getvalue(), mimetype='text/csv')
    response.headers["Content-Disposition"] = "attachment; filename=inventaire_netscan.csv"
    return response