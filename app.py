import os
from datetime import datetime, date
from decimal import Decimal
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, make_response
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import func
from models import db, Author, Publication, Payment, ActivityLog

app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)
database_url = os.environ.get(
    "DATABASE_URL",
    "sqlite:///" + os.path.join(app.instance_path, "cureeya.db")
)

if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "local-demo-change-this-secret"),
    SQLALCHEMY_DATABASE_URI=database_url,
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
)
db.init_app(app)
csrf = CSRFProtect(app)

STATUSES = ["Drafting", "Pending Submission", "Submitted", "Under Review", "Accepted", "Rejected"]

def log_activity(entity_type, entity_id, action, detail=""):
    db.session.add(ActivityLog(entity_type=entity_type, entity_id=entity_id, action=action, detail=detail))

def author_financials(author):
    paid = sum(float(p.amount) for p in author.payments)
    fee = float(author.agreed_fee or 0)
    return {"paid": paid, "balance": max(0, fee-paid),
            "status": "Fully paid" if fee > 0 and paid >= fee else ("Partially paid" if paid > 0 else "Unpaid")}

def money(v):
    return round(float(v or 0), 2)

@app.template_filter("inr")
def inr(value):
    return "₹{:,.0f}".format(float(value or 0))

@app.context_processor
def inject_globals():
    return {"publication_statuses": STATUSES, "current_year": datetime.now().year}

@app.route("/")
def dashboard():
    authors = Author.query.order_by(Author.name).all()
    pubs = Publication.query.all()
    confirmed_sales = sum(float(a.agreed_fee or 0) for a in authors)
    collections = sum(float(p.amount) for p in Payment.query.all())
    outstanding = max(0, confirmed_sales-collections)
    decided = sum(1 for p in pubs if p.status in ("Accepted", "Rejected"))
    accepted = sum(1 for p in pubs if p.status == "Accepted")
    rejected = sum(1 for p in pubs if p.status == "Rejected")
    under_review = sum(1 for p in pubs if p.status == "Under Review")
    collection_rate = (collections/confirmed_sales*100) if confirmed_sales else 0
    acceptance_rate = accepted/decided*100 if decided else 0
    rejection_rate = rejected/decided*100 if decided else 0
    review_rate = under_review/len(pubs)*100 if pubs else 0
    status_counts = {s: sum(1 for p in pubs if p.status == s) for s in STATUSES}
    months = []
    for month in range(1, 13):
        months.append(datetime(datetime.now().year, month, 1).strftime("%b"))
    monthly_sales = [0]*12
    monthly_collections = [0]*12
    for a in authors:
        if a.sale_date and a.sale_date.year == datetime.now().year:
            monthly_sales[a.sale_date.month-1] += float(a.agreed_fee or 0)
    for p in Payment.query.all():
        if p.payment_date and p.payment_date.year == datetime.now().year:
            monthly_collections[p.payment_date.month-1] += float(p.amount)
    recent_activity = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(8).all()
    recent_publications = Publication.query.order_by(Publication.updated_at.desc()).limit(5).all()
    return render_template("dashboard.html", authors=authors, pubs=pubs,
        confirmed_sales=confirmed_sales, collections=collections, outstanding=outstanding,
        collection_rate=collection_rate, acceptance_rate=acceptance_rate,
        rejection_rate=rejection_rate, review_rate=review_rate,
        accepted=accepted, rejected=rejected, under_review=under_review,
        status_counts=status_counts, months=months, monthly_sales=monthly_sales,
        monthly_collections=monthly_collections, recent_activity=recent_activity,
        recent_publications=recent_publications)

@app.route("/authors")
def authors():
    q=request.args.get("q","").strip()
    query=Author.query
    if q:
        query=query.filter(Author.name.ilike(f"%{q}%") | Author.institution.ilike(f"%{q}%"))
    rows=query.order_by(Author.name).all()
    return render_template("authors.html", authors=rows, q=q)

@app.route("/authors/create", methods=["POST"])
def author_create():
    try:
        fee=float(request.form.get("agreed_fee", 20000))
        if fee < 0: raise ValueError()
        a=Author(name=request.form["name"].strip(), institution=request.form.get("institution","").strip(),
                 email=request.form.get("email","").strip(), agreed_fee=fee,
                 sale_date=date.fromisoformat(request.form.get("sale_date") or date.today().isoformat()))
        if not a.name: raise ValueError()
        db.session.add(a); db.session.flush()
        log_activity("Author",a.id,"Created",a.name)
        db.session.commit(); flash("Author created.","success")
    except (ValueError, KeyError):
        db.session.rollback(); flash("Please enter valid author details.","error")
    return redirect(url_for("authors"))

@app.route("/authors/<int:author_id>/edit", methods=["POST"])
def author_edit(author_id):
    a=Author.query.get_or_404(author_id)
    try:
        a.name=request.form["name"].strip()
        a.institution=request.form.get("institution","").strip()
        a.email=request.form.get("email","").strip()
        fee=float(request.form.get("agreed_fee",a.agreed_fee))
        if fee < sum(float(p.amount) for p in a.payments): raise ValueError()
        a.agreed_fee=fee
        a.sale_date=date.fromisoformat(request.form.get("sale_date") or date.today().isoformat())
        log_activity("Author",a.id,"Updated",a.name)
        db.session.commit(); flash("Author updated.","success")
    except (ValueError, KeyError):
        db.session.rollback(); flash("Invalid details or fee below payments received.","error")
    return redirect(url_for("authors"))

@app.route("/authors/<int:author_id>/delete", methods=["POST"])
def author_delete(author_id):
    a=Author.query.get_or_404(author_id)
    if a.publications or a.payments:
        flash("Cannot delete author with linked publications or payments.","error")
    else:
        log_activity("Author",a.id,"Deleted",a.name); db.session.delete(a); db.session.commit()
        flash("Author deleted.","success")
    return redirect(url_for("authors"))

@app.route("/publications")
def publications():
    q=request.args.get("q","").strip()
    status=request.args.get("status","")
    query=Publication.query.join(Author)
    if q:
        query=query.filter(Publication.title.ilike(f"%{q}%") | Publication.journal.ilike(f"%{q}%") | Author.name.ilike(f"%{q}%"))
    if status in STATUSES: query=query.filter(Publication.status==status)
    rows=query.order_by(Publication.updated_at.desc()).all()
    return render_template("publications.html", publications=rows, q=q, selected_status=status, authors=Author.query.order_by(Author.name).all())

@app.route("/publications/create", methods=["POST"])
def publication_create():
    try:
        author_id=int(request.form["author_id"])
        if not Author.query.get(author_id): raise ValueError()
        status=request.form.get("status","Drafting")
        if status not in STATUSES: raise ValueError()
        pub=Publication(author_id=author_id,title=request.form["title"].strip(),
            journal=request.form.get("journal","").strip(),status=status,
            submitted_date=date.fromisoformat(request.form["submitted_date"]) if request.form.get("submitted_date") else None)
        if not pub.title: raise ValueError()
        db.session.add(pub); db.session.flush(); log_activity("Publication",pub.id,"Created",pub.title)
        db.session.commit(); flash("Publication added.","success")
    except (ValueError, KeyError):
        db.session.rollback(); flash("Invalid publication details.","error")
    return redirect(url_for("publications"))

@app.route("/publications/<int:publication_id>/update", methods=["POST"])
def publication_update(publication_id):
    pub=Publication.query.get_or_404(publication_id)
    status=request.form.get("status")
    if status not in STATUSES:
        flash("Invalid status.","error")
    else:
        old=pub.status; pub.status=status
        if request.form.get("title"): pub.title=request.form["title"].strip()
        if request.form.get("journal") is not None: pub.journal=request.form["journal"].strip()
        pub.updated_at=datetime.utcnow()
        log_activity("Publication",pub.id,"Status changed",f"{old} → {status}")
        db.session.commit(); flash("Publication updated.","success")
    return redirect(url_for("publications"))

@app.route("/publications/<int:publication_id>/delete", methods=["POST"])
def publication_delete(publication_id):
    pub=Publication.query.get_or_404(publication_id)
    log_activity("Publication",pub.id,"Deleted",pub.title)
    db.session.delete(pub); db.session.commit(); flash("Publication deleted.","success")
    return redirect(url_for("publications"))

@app.route("/finance")
def finance():
    authors=Author.query.order_by(Author.name).all()
    total_sales=sum(float(a.agreed_fee or 0) for a in authors)
    total_collections=sum(float(p.amount) for p in Payment.query.all())
    monthly={}
    for a in authors:
        if a.sale_date:
            key=a.sale_date.strftime("%Y-%m")
            monthly.setdefault(key,{"sales":0,"collections":0})
            monthly[key]["sales"]+=float(a.agreed_fee or 0)
    for p in Payment.query.all():
        key=p.payment_date.strftime("%Y-%m")
        monthly.setdefault(key,{"sales":0,"collections":0})
        monthly[key]["collections"]+=float(p.amount)
    payment_rows=Payment.query.order_by(Payment.payment_date.desc()).limit(30).all()
    return render_template("finance.html", authors=authors, total_sales=total_sales,
        total_collections=total_collections, outstanding=max(0,total_sales-total_collections),
        collection_rate=(total_collections/total_sales*100 if total_sales else 0),
        monthly=sorted(monthly.items()), payment_rows=payment_rows)

@app.route("/payments/create", methods=["POST"])
def payment_create():
    try:
        author=Author.query.get_or_404(int(request.form["author_id"]))
        amount=float(request.form["amount"])
        paid=sum(float(p.amount) for p in author.payments)
        balance=float(author.agreed_fee)-paid
        if amount<=0 or amount>balance: raise ValueError("amount")
        payment=Payment(author_id=author.id,amount=amount,
            payment_date=date.fromisoformat(request.form.get("payment_date") or date.today().isoformat()),
            reference=request.form.get("reference","").strip())
        db.session.add(payment); db.session.flush()
        log_activity("Payment",payment.id,"Payment recorded",f"{author.name}: ₹{amount:,.2f}")
        db.session.commit(); flash("Payment recorded and balances recalculated.","success")
    except (ValueError, KeyError):
        db.session.rollback(); flash("Invalid payment. Amount must be positive and no greater than outstanding balance.","error")
    return redirect(url_for("finance"))

@app.route("/export/payments.csv")
def export_payments():
    import csv, io
    output=io.StringIO(); writer=csv.writer(output)
    writer.writerow(["Payment ID","Author","Amount INR","Payment Date","Reference"])
    for p in Payment.query.order_by(Payment.payment_date.desc()).all():
        writer.writerow([p.id,p.author.name,p.amount,p.payment_date.isoformat(),p.reference])
    response=make_response(output.getvalue())
    response.headers["Content-Disposition"]="attachment; filename=cureeya-payments.csv"
    response.headers["Content-Type"]="text/csv; charset=utf-8"
    return response

@app.route("/api/dashboard")
def api_dashboard():
    authors=Author.query.all(); pubs=Publication.query.all()
    sales=sum(float(a.agreed_fee or 0) for a in authors)
    collected=sum(float(p.amount) for p in Payment.query.all())
    return jsonify({"authors":len(authors),"publications":len(pubs),"confirmed_sales":sales,
        "collections":collected,"outstanding":max(0,sales-collected),
        "collection_rate":round(collected/sales*100,2) if sales else 0})

@app.route("/api/search")
def workspace_search():
    q=request.args.get("q","").strip()[:100]
    if len(q)<2:
        return jsonify({"results":[]})

    pattern=f"%{q}%"
    publications=(Publication.query.join(Author)
        .filter(Publication.title.ilike(pattern) | Publication.journal.ilike(pattern) | Author.name.ilike(pattern))
        .order_by(Publication.updated_at.desc()).limit(5).all())
    authors=(Author.query
        .filter(Author.name.ilike(pattern) | Author.institution.ilike(pattern))
        .order_by(Author.name).limit(5).all())
    results=[
        {"kind":"Manuscript","title":p.title,
         "detail":" · ".join(part for part in (p.author.name,p.journal) if part),
         "status":p.status,"href":url_for("publications",q=q)}
        for p in publications
    ]
    results.extend(
        {"kind":"Author","title":a.name,
         "detail":a.institution or "Institution not listed",
         "status":inr(a.agreed_fee),"href":url_for("authors",q=q)}
        for a in authors
    )
    return jsonify({"results":results})

@app.cli.command("seed")
def seed_command():
    from seed import seed
    seed()
    print("Demo data seeded.")

def initialize_database():
    with app.app_context():
        db.create_all()
        from seed import seed
        seed()

# Render runs this app through Gunicorn (app:app), so the __main__ block is
# not executed. Initialize tables and demo seed during module import.
initialize_database()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "0") == "1")
