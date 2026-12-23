"""DEVELOPMENT sample suppliers and quality issues.

Everything here is fictional demo content. It is only ever loaded by the
explicit command `python -m app.seed`, never automatically, and the command
refuses to run when ENVIRONMENT=production. It does not create user accounts.
"""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.enums import IssueSeverity, IssueStatus, Role, SupplierStatus
from app.models.quality_issue import QualityIssue
from app.models.supplier import Supplier
from app.models.user import User
from app.services.quality_issue_service import next_issue_number

COMPANY = "Orion Auto Components Pvt Ltd"

# Former development login accounts. `python -m app.seed` does not create these.
# `python -m app.reset_demo_users --confirm` deletes exactly these emails.
# email, full name, role, company, phone, supplier code (supplier users only)
USERS = [
    ("admin@orionauto.example", "Arjun Mehta", Role.ADMIN, COMPANY, "+91 484 555 0001", None),
    ("manager@orionauto.example", "Meera Krishnan", Role.QUALITY_MANAGER, COMPANY, "+91 484 555 0002", None),
    ("priya.nair@orionauto.example", "Priya Nair", Role.QUALITY_ENGINEER, COMPANY, "+91 484 555 0003", None),
    ("rahul.menon@orionauto.example", "Rahul Menon", Role.QUALITY_ENGINEER, COMPANY, "+91 484 555 0004", None),
    ("anita.thomas@orionauto.example", "Anita Thomas", Role.QUALITY_ENGINEER, COMPANY, "+91 484 555 0005", None),
    ("suresh.varma@abcmfg.example", "Suresh Varma", Role.SUPPLIER_USER, "ABC Manufacturing Pvt Ltd", "+91 484 555 0101", "SUP-001"),
    ("karthik.rajan@southernforge.example", "Karthik Rajan", Role.SUPPLIER_USER, "Southern Forge & Alloys Ltd", "+91 44 5550 0103", "SUP-003"),
]

# code, name, company, contact, email, phone, address, city, state, rating, status
SUPPLIERS = [
    ("SUP-001", "ABC Manufacturing", "ABC Manufacturing Pvt Ltd", "Suresh Varma", "suresh.varma@abcmfg.example", "+91 484 555 0101", "Plot 14, Kakkanad Industrial Area", "Kochi", "Kerala", 92, SupplierStatus.ACTIVE),
    ("SUP-002", "Precision Castings Pvt Ltd", "Precision Castings Pvt Ltd", "Meena Iyer", "meena.iyer@precisioncast.example", "+91 422 555 0102", "22 SIDCO Estate, Kurichi", "Coimbatore", "Tamil Nadu", 88, SupplierStatus.ACTIVE),
    ("SUP-003", "Southern Forge & Alloys", "Southern Forge & Alloys Ltd", "Karthik Rajan", "karthik.rajan@southernforge.example", "+91 44 5550 0103", "7 Ambattur Industrial Estate", "Chennai", "Tamil Nadu", 74, SupplierStatus.ACTIVE),
    ("SUP-004", "Apex Fasteners India", "Apex Fasteners India Pvt Ltd", "Nikhil Deshmukh", "nikhil.d@apexfasteners.example", "+91 20 5550 0104", "B-31 MIDC Bhosari", "Pune", "Maharashtra", 95, SupplierStatus.ACTIVE),
    ("SUP-005", "Deccan Polymers", "Deccan Polymers Pvt Ltd", "Farah Khan", "farah.khan@deccanpoly.example", "+91 80 5550 0105", "45 Peenya 2nd Stage", "Bengaluru", "Karnataka", 81, SupplierStatus.ACTIVE),
    ("SUP-006", "Western Machining Works", "Western Machining Works", "Hiren Patel", "hiren.patel@westernmachining.example", "+91 281 555 0106", "Survey 118, Aji GIDC", "Rajkot", "Gujarat", 67, SupplierStatus.ACTIVE),
    ("SUP-007", "Malabar Electronics", "Malabar Electronics Pvt Ltd", "Anjali Menon", "anjali.menon@malabarelec.example", "+91 487 555 0107", "Kinfra Park, Koratty", "Thrissur", "Kerala", 90, SupplierStatus.INACTIVE),
    ("SUP-008", "Northern Tooling Co.", "Northern Tooling Co.", "Gurpreet Singh", "gurpreet.singh@northerntooling.example", "+91 161 555 0108", "Focal Point Phase 5", "Ludhiana", "Punjab", 58, SupplierStatus.SUSPENDED),
]

# Dates are expressed as "days before today" so the demo data always looks current.
# supplier code, title, part no, part name, drawing, material, defect type, description,
# severity, status, reported (days ago), due (days after reported), engineer e-mail (or None),
# quantity inspected, quantity affected
S = IssueSeverity
T = IssueStatus
PRIYA, RAHUL, ANITA = (
    "priya.nair@orionauto.example",
    "rahul.menon@orionauto.example",
    "anita.thomas@orionauto.example",
)
ISSUES = [
    ("SUP-001", "Bore diameter out of tolerance on bearing housings", "BRG-1024", "Bearing Housing", "DRW-BRG-1024-C", "EN8 Carbon Steel", "Dimension Out of Tolerance",
     "Bore diameter measured 62.08 mm against 62.00 +0.03/-0.00 mm on 14 of 50 inspected units.", S.HIGH, T.UNDER_REVIEW, 5, 14, PRIYA, 50, 14),
    ("SUP-002", "Subsurface porosity in pump casing pressure wall", "CST-2210", "Pump Casing", "DRW-CST-2210-B", "Grey Cast Iron FG260", "Porosity",
     "Subsurface porosity detected by X-ray inspection in the pressure-bearing wall. Lot placed on hold.", S.CRITICAL, T.CONTAINMENT, 4, 10, PRIYA, 30, 6),
    ("SUP-003", "Linear surface cracks on connecting rod blanks", "FRG-0457", "Connecting Rod Blank", "DRW-FRG-0457-A", "42CrMo4 Alloy Steel", "Surface Defect",
     "Linear surface indications found after magnetic particle inspection.", S.HIGH, T.OPEN, 3, 14, RAHUL, 80, 5),
    ("SUP-001", "Journal surface finish above maximum Ra", "SFT-3308", "Drive Shaft", "DRW-SFT-3308-D", "EN24 Alloy Steel", "Surface Finish Out of Tolerance",
     "Ra measured 1.9 um against 1.6 um maximum on the journal surface. Re-grinding trial completed.", S.MEDIUM, T.VERIFICATION, 9, 14, PRIYA, 40, 9),
    ("SUP-005", "Incomplete fill on sensor housing ribs", "PLS-7781", "Sensor Housing Cover", "DRW-PLS-7781-A", "PA66-GF30", "Short Shot",
     "Incomplete fill at rib features; parts do not conform to the drawing.", S.MEDIUM, T.UNDER_REVIEW, 7, 14, RAHUL, 200, 12),
    ("SUP-006", "Cross-drilled port diameter oversize on valve bodies", "MCH-5512", "Valve Body", "DRW-MCH-5512-B", "Aluminium 6061-T6", "Incorrect Hole Diameter",
     "Cross-drilled port measures 8.35 mm against 8.00 +0.05/-0.00 mm on 11 of 60 inspected valve bodies.", S.HIGH, T.OPEN, 2, 14, ANITA, 60, 11),
    ("SUP-004", "Bolts supplied in grade 8.8 instead of 10.9", "FST-0091", "Flange Bolt M12", "DRW-FST-0091-A", "Alloy Steel Grade 10.9", "Material Mismatch",
     "Material certificate shows grade 8.8 instead of the required grade 10.9. Hardness test confirms the deviation.", S.CRITICAL, T.CORRECTIVE_ACTION, 6, 9, ANITA, 500, 120),
    ("SUP-007", "Open circuit on controller board connector J4", "PCB-4420", "Controller Board Assembly", "DRW-PCB-4420-E", "FR-4 Laminate", "Electrical Continuity Failure",
     "Open circuit on connector J4 pins 3-4 during end-of-line continuity test; cold solder joints identified.", S.LOW, T.CLOSED, 22, 14, RAHUL, 150, 3),
    ("SUP-008", "Fixture plate flatness deviation", "TLG-1180", "Fixture Plate", "DRW-TLG-1180-A", "Tool Steel D2", "Dimension Out of Tolerance",
     "Flatness measured 0.32 mm against 0.10 mm maximum.", S.MEDIUM, T.CLOSED, 27, 14, ANITA, 10, 4),
    ("SUP-003", "Crankshaft core hardness below specification", "FRG-0512", "Crankshaft Forging", "DRW-FRG-0512-C", "C45 Carbon Steel", "Hardness Out of Spec",
     "Core hardness measured 248 HB against the 255-302 HB requirement.", S.HIGH, T.CORRECTIVE_ACTION, 1, 14, PRIYA, 25, 7),
    ("SUP-002", "Gearbox covers damaged in transit", "CST-2305", "Gearbox Cover", "DRW-CST-2305-A", "Aluminium ADC12", "Packaging Damage",
     "Cartons crushed on arrival; two covers show scratches on the mounting face.", S.LOW, T.OPEN, 1, 18, RAHUL, 45, 2),
    ("SUP-001", "Burrs on bearing sleeve oil grooves", "BRG-1031", "Bearing Sleeve", "DRW-BRG-1031-B", "SAE 52100 Steel", "Surface Defect",
     "Sharp burrs present on the oil groove edges. Deburring process change submitted for verification.", S.LOW, T.VERIFICATION, 12, 14, PRIYA, 100, 8),
    ("SUP-004", "Washers supplied with wrong inner diameter", "FST-0140", "Flat Washer", "DRW-FST-0140-A", "Zinc-plated Steel", "Incorrect Component Specification",
     "Washer inner diameter is 13 mm; BOM revision C calls for 12.5 mm. Not yet assigned.", S.MEDIUM, T.OPEN, 0, 14, None, 300, 300),
]

# Emails of the old development login accounts. Used only to delete them.
DEMO_USER_EMAILS = frozenset(email for email, *_rest in USERS)


class SeedError(Exception):
    pass


def _issue_creator(db: Session) -> User | None:
    """An internal user who can be recorded as the creator of sample issues."""
    internal = (Role.ADMIN.value, Role.QUALITY_MANAGER.value, Role.QUALITY_ENGINEER.value)
    return db.scalars(select(User).where(User.role.in_(internal)).order_by(User.id)).first()


def seed_demo_data(db: Session, *, reset: bool = False) -> dict[str, int]:
    """Insert sample suppliers and, when an internal user already exists, sample issues.

    This never creates user accounts. ``reset=True`` is rejected so the command
    cannot truncate suppliers, issues or documents.
    """
    if settings.is_production:
        raise SeedError("Refusing to load demo data when ENVIRONMENT=production.")
    if reset:
        raise SeedError(
            "Refusing to wipe tables. Remove development demo accounts with "
            "`python -m app.reset_demo_users --confirm`. That command keeps suppliers, "
            "quality issues and documents."
        )

    existing = {supplier.supplier_code: supplier for supplier in db.scalars(select(Supplier)).all()}
    created_suppliers = 0
    for code, name, company, contact, email, phone, address, city, state, rating, status in SUPPLIERS:
        if code in existing:
            continue
        supplier = Supplier(
            supplier_code=code, name=name, company_name=company, contact_person=contact,
            email=email, phone=phone, address=address, city=city, state=state, country="India",
            quality_rating=rating, status=status.value,
        )
        db.add(supplier)
        existing[code] = supplier
        created_suppliers += 1
    if created_suppliers:
        db.flush()

    has_issues = db.scalars(select(QualityIssue.id).limit(1)).first() is not None
    creator = _issue_creator(db)
    created_issues = 0
    if not has_issues and creator is not None:
        for (supplier_code, title, part_no, part_name, drawing, material, defect, description,
             severity, status, days_ago, due_days, _engineer_email, inspected, affected) in ISSUES:
            supplier = existing.get(supplier_code)
            if supplier is None:
                continue
            reported = date.today() - timedelta(days=days_ago)
            db.add(
                QualityIssue(
                    issue_number=next_issue_number(db),
                    supplier_id=supplier.id,
                    title=title, description=description, part_number=part_no, part_name=part_name,
                    drawing_number=drawing, material=material, defect_type=defect,
                    quantity_inspected=inspected, quantity_affected=affected,
                    severity=severity.value, status=status.value,
                    reported_date=reported, due_date=reported + timedelta(days=due_days),
                    assigned_engineer_id=None,
                    created_by_id=creator.id,
                )
            )
            db.flush()
            created_issues += 1
    db.commit()
    return {
        "users": 0,
        "suppliers": created_suppliers,
        "quality_issues": created_issues,
        "issues_pending_user": int(not has_issues and creator is None),
    }
