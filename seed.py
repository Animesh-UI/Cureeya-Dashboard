from datetime import date, datetime, timedelta
from models import db, Author, Publication, Payment, ActivityLog

def seed():
    if Author.query.count():
        return
    names=[
        ("Author 01","Northstar Institute",10000),
        ("Author 02","Crescent University",15000),
        ("Author 03","Meridian Research Centre",18000),
        ("Author 04","Pioneer College",10000),
        ("Author 05","Aster University",20000),
        ("Author 06","Summit Institute",10000),
        ("Author 07","Bluebell University",8000),
        ("Author 08","Orchid Research Centre",10000),
        ("Author 09","Evergreen College",15000),
        ("Author 10","Westbridge Institute",20000),
    ]
    fees=[20000]*10
    sales_dates=[date(2026,8,5),date(2026,8,18),date(2026,9,2),date(2026,9,14),
        date(2026,10,4),date(2026,10,19),date(2026,11,3),date(2026,11,17),
        date(2026,12,2),date(2026,12,8)]
    authors=[]
    for i,(name,inst,paid) in enumerate(names):
        a=Author(name=name,institution=inst,email=f"author{i+1:02}@example.test",
                 agreed_fee=fees[i],sale_date=sales_dates[i])
        db.session.add(a); authors.append((a,paid))
    db.session.flush()
    # Break each author's cumulative paid amount into dated transactions.
    month_dates=[date(2026,8,12),date(2026,9,15),date(2026,10,20),date(2026,11,18),date(2026,12,9)]
    for idx,(a,total) in enumerate(authors):
        pieces=[]
        if total>=20000: pieces=[10000,10000]
        elif total>=18000: pieces=[10000,8000]
        elif total>=15000: pieces=[10000,5000]
        elif total>=10000: pieces=[5000,5000]
        elif total>=8000: pieces=[4000,4000]
        else: pieces=[total]
        for j,amount in enumerate(pieces):
            db.session.add(Payment(author_id=a.id,amount=amount,
                payment_date=month_dates[(idx+j)%len(month_dates)],
                reference=f"DEMO-{idx+1:02}-{j+1}"))
    pub_data=[
        ("AI-Assisted Literature Mapping in Clinical Research","Journal of Applied Research","Accepted"),
        ("Digital Workflow Adoption in Academic Institutions","Research Systems Quarterly","Under Review"),
        ("A Review of Data Quality in Health Studies","Health Analytics Review","Rejected"),
        ("Responsible Automation for Research Administration","Open Research Methods","Submitted"),
        ("Institutional Collaboration Patterns","Academic Insights","Drafting"),
        ("Metadata Standards for Publication Tracking","Journal of Knowledge Systems","Pending Submission"),
        ("A Practical Framework for Research Operations","Research Management Review","Under Review"),
        ("Payment Transparency in Academic Services","Social Science Methods","Accepted"),
        ("AI Tools for Evidence Synthesis","Evidence Practice","Submitted"),
        ("Operational Dashboards for Research Teams","Digital Administration Journal","Drafting"),
        ("Ethics and Human Oversight in AI Workflows","Responsible Computing","Rejected"),
        ("Improving Manuscript Lifecycle Visibility","Open Research Methods","Pending Submission"),
    ]
    statuses=["Drafting","Pending Submission","Submitted","Under Review","Accepted","Rejected"]
    for i,(title,journal,status) in enumerate(pub_data):
        db.session.add(Publication(author_id=authors[i%10][0].id,title=title,journal=journal,status=status,
            submitted_date=date(2026,9,1)+timedelta(days=i*5) if status not in ("Drafting","Pending Submission") else None,
            updated_at=datetime(2026,12,1)+timedelta(days=i)))
    db.session.add(ActivityLog(entity_type="System",entity_id=0,action="Demo dataset initialized",
                               detail="All records are synthetic."))
    db.session.commit()

if __name__ == "__main__":
    from app import app
    with app.app_context():
        db.create_all()
        seed()
        print("Seeded Cureeya Insight demo database.")
