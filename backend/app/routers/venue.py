from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from ..core.deps import get_current_user
from ..database import get_db
from ..models import Event, EventLayoutReservation, GuestSeating, SalonUser, VenueLayout, VenueTable
from ..schemas import GuestSeatIn, GuestSeatOut, VenueLayoutIn, VenueLayoutOut, VenueTableOut

router = APIRouter(prefix="/venue", tags=["venue"])


@router.get("/layouts", response_model=list[VenueLayoutOut])
def list_layouts(user: SalonUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(VenueLayout)
        .options(joinedload(VenueLayout.tables))
        .filter(VenueLayout.salon_id == user.salon_id)
        .all()
    )


MAX_LAYOUTS_PER_SALON = 3


@router.post("/layouts", response_model=VenueLayoutOut)
def create_layout(body: VenueLayoutIn, user: SalonUser = Depends(get_current_user), db: Session = Depends(get_db)):
    existing_count = db.query(VenueLayout).filter(VenueLayout.salon_id == user.salon_id).count()
    if existing_count >= MAX_LAYOUTS_PER_SALON:
        raise HTTPException(status_code=400, detail=f"En fazla {MAX_LAYOUTS_PER_SALON} salon oluşturulabilir")

    layout = VenueLayout(
        salon_id=user.salon_id,
        name=body.name,
        canvas_width=body.canvas_width,
        canvas_height=body.canvas_height,
        stage=body.stage,
        walls=body.walls,
    )
    db.add(layout)
    db.flush()

    for t in body.tables:
        db.add(VenueTable(layout_id=layout.id, **t.model_dump(exclude={"id"})))

    db.commit()
    db.refresh(layout)
    return layout


@router.get("/layouts/{layout_id}", response_model=VenueLayoutOut)
def get_layout(layout_id: str, user: SalonUser = Depends(get_current_user), db: Session = Depends(get_db)):
    layout = (
        db.query(VenueLayout)
        .options(joinedload(VenueLayout.tables))
        .filter(VenueLayout.id == layout_id, VenueLayout.salon_id == user.salon_id)
        .first()
    )
    if not layout:
        raise HTTPException(status_code=404, detail="Layout bulunamadı")
    return layout


@router.put("/layouts/{layout_id}", response_model=VenueLayoutOut)
def save_layout(
    layout_id: str, body: VenueLayoutIn, user: SalonUser = Depends(get_current_user), db: Session = Depends(get_db)
):
    layout = (
        db.query(VenueLayout)
        .options(joinedload(VenueLayout.tables))
        .filter(VenueLayout.id == layout_id, VenueLayout.salon_id == user.salon_id)
        .first()
    )
    if not layout:
        raise HTTPException(status_code=404, detail="Layout bulunamadı")

    layout.name = body.name
    layout.canvas_width = body.canvas_width
    layout.canvas_height = body.canvas_height
    layout.stage = body.stage
    layout.walls = body.walls

    # Keep surviving table IDs so their guest assignments follow renumbering.
    remaining = {table.id: table for table in layout.tables}
    for t in body.tables:
        values = t.model_dump(exclude={"id"})
        if t.id is None:
            db.add(VenueTable(layout_id=layout.id, **values))
            continue
        table = remaining.pop(t.id, None)
        if table is None:
            raise HTTPException(status_code=409, detail="Masa listesi değişti. Sayfayı yenileyin.")
        for key, value in values.items():
            setattr(table, key, value)
    for table in remaining.values():
        db.delete(table)

    db.commit()
    db.refresh(layout)
    return layout


@router.delete("/layouts/{layout_id}", status_code=204)
def delete_layout(layout_id: str, user: SalonUser = Depends(get_current_user), db: Session = Depends(get_db)):
    layout = db.query(VenueLayout).filter(VenueLayout.id == layout_id, VenueLayout.salon_id == user.salon_id).first()
    if not layout:
        raise HTTPException(status_code=404, detail="Layout bulunamadı")
    # Keep events and any reservations for other layouts intact.
    db.query(Event).filter(
        Event.salon_id == user.salon_id, Event.layout_id == layout.id
    ).update({Event.layout_id: None}, synchronize_session=False)
    db.query(EventLayoutReservation).filter(
        EventLayoutReservation.layout_id == layout.id,
        EventLayoutReservation.event_id.in_(db.query(Event.id).filter(Event.salon_id == user.salon_id)),
    ).delete(synchronize_session=False)
    db.delete(layout)
    db.commit()


# ─── Guest seating (per event) ────────────────────────────────────────────────

def _get_own_event(event_id: str, salon_id: str, db: Session):
    event = db.query(Event).filter(Event.id == event_id, Event.salon_id == salon_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Etkinlik bulunamadı")
    return event


@router.get("/events/{event_id}/seatings", response_model=list[GuestSeatOut])
def list_seatings(event_id: str, user: SalonUser = Depends(get_current_user), db: Session = Depends(get_db)):
    _get_own_event(event_id, user.salon_id, db)
    return db.query(GuestSeating).filter(GuestSeating.event_id == event_id).all()


@router.put("/events/{event_id}/seatings", response_model=list[GuestSeatOut])
def save_seatings(
    event_id: str,
    body: list[GuestSeatIn],
    user: SalonUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_own_event(event_id, user.salon_id, db)
    # Validate that every supplied table_id belongs to this salon's layouts
    if body:
        table_ids = {s.table_id for s in body if s.table_id}
        if table_ids:
            valid_ids = {
                r[0] for r in db.query(VenueTable.id)
                .join(VenueLayout, VenueTable.layout_id == VenueLayout.id)
                .filter(VenueLayout.salon_id == user.salon_id, VenueTable.id.in_(table_ids))
                .all()
            }
            if table_ids - valid_ids:
                raise HTTPException(status_code=403, detail="Geçersiz masa referansı")
    db.query(GuestSeating).filter(GuestSeating.event_id == event_id).delete()
    db.flush()
    rows = [GuestSeating(event_id=event_id, **s.model_dump()) for s in body]
    db.add_all(rows)
    db.commit()
    return rows
