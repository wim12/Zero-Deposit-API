# app/routers/properties.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.models import Property, User, Role
from app.schemas import PropertyOut, PropertyCreate
from app.config import settings

router = APIRouter(prefix="/properties", tags=["properties"])

@router.get("", response_model=list[PropertyOut])
def list_properties(
    skip: int = 0,
    limit: int = settings.default_page_size,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    limit = min(limit, settings.max_page_size)
    return db.query(Property).offset(skip).limit(limit).all()


@router.get("/search", response_model=list[PropertyOut])
def search_properties(
    address: str | None = None,
    postcode: str | None = None,
    city: str | None = None,
    skip: int = 0,
    limit: int = settings.default_page_size,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not any([address, postcode, city]):
        raise HTTPException(status_code=400, detail="At least one search parameter is required")

    limit = min(limit, settings.max_page_size)
    query = db.query(Property)
    if address:
        query = query.filter(Property.address.ilike(f"%{address}%"))
    if postcode:
        query = query.filter(Property.postcode.ilike(f"%{postcode}%"))
    if city:
        query = query.filter(Property.city.ilike(f"%{city}%"))

    return query.offset(skip).limit(limit).all()

@router.get("/{property_id}", response_model=PropertyOut)
def get_property(
    property_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prop = db.get(Property, property_id)
    if prop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found")
    return prop

@router.post("", response_model=PropertyOut, status_code=status.HTTP_201_CREATED)
def create_property(
    payload: PropertyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prop = Property(**payload.model_dump(), created_by_id=current_user.id)
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return prop

@router.delete("/{property_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_property(
    property_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prop = db.get(Property, property_id)
    if prop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found")

    if prop.created_by_id != current_user.id and current_user.role != Role.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this property")

    db.delete(prop)
    db.commit()