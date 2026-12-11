"""Standalone Digital Twin API routes."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/v1/digital-twin", tags=["digital-twin"])


class DigitalTwinFactRequest(BaseModel):
    category: str
    title: str
    content: str
    fact_id: str = ""


@router.get("")
def get_digital_twin():
    """Return the locally stored, user-approved Digital Twin profile."""
    from openjarvis.tools.digital_twin import get_digital_twin_store

    return get_digital_twin_store().summary()


@router.post("/facts")
def save_digital_twin_fact(body: DigitalTwinFactRequest):
    """Create or update a profile fact explicitly supplied by the user."""
    from openjarvis.tools.digital_twin import get_digital_twin_store

    try:
        item = get_digital_twin_store().save(
            body.category, body.title, body.content, fact_id=body.fact_id
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"item": item}


@router.delete("/facts/{fact_id}")
def delete_digital_twin_fact(fact_id: str):
    """Delete a user-controlled Digital Twin fact."""
    from openjarvis.tools.digital_twin import get_digital_twin_store

    if not get_digital_twin_store().delete(fact_id):
        raise HTTPException(status_code=404, detail="Digital Twin fact not found")
    return {"status": "deleted", "fact_id": fact_id}
