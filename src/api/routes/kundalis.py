"""FastAPI routes for Kundali Workbench management.

Provides:
- Kundalis CRUD, search, and duplication
- Default personal kundali management
- Folders & Tags management (with cascade option)
- JSON Import / Export (idempotent, no duplicates)
- Database Backup & Safe Restore
"""

import os
import tempfile
from pathlib import Path
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query, UploadFile, File, Response, Depends
from fastapi.responses import FileResponse, JSONResponse

from src.api.dependencies import get_engine
from src.astro.core import AstroEngine
from src.storage.app_db import AppDatabase, get_default_app_db_path
from src.api.schemas import (
    KundaliCreate,
    KundaliUpdate,
    KundaliResponse,
    DuplicateKundaliRequest,
    FolderCreate,
    FolderResponse,
    TagCreate,
    TagResponse,
    JSONImportResponse,
)

router = APIRouter(prefix="/api/v1", tags=["kundalis"])


def get_app_db() -> AppDatabase:
    """Dependency provider for AppDatabase, respecting APP_DB_PATH."""
    return AppDatabase(get_default_app_db_path())


# -----------------------------------------------------------------------------
# Kundalis CRUD & Search
# -----------------------------------------------------------------------------

@router.get("/kundalis", response_model=List[KundaliResponse])
def list_kundalis(
    q: Optional[str] = Query(None, description="Search query by name, place, notes"),
    folder_id: Optional[str] = Query(None, description="Filter by folder ID"),
    tag_id: Optional[str] = Query(None, description="Filter by tag ID"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AppDatabase = Depends(get_app_db),
):
    """Lists saved Kundalis with optional search and filters."""
    return db.list_kundalis(search=q, folder_id=folder_id, tag_id=tag_id, limit=limit, offset=offset)


@router.post("/kundalis", response_model=KundaliResponse, status_code=201)
def create_kundali(
    payload: KundaliCreate,
    db: AppDatabase = Depends(get_app_db),
):
    """Creates a new Kundali profile with server-derived UTC and range validation."""
    try:
        record = db.create_kundali(
            name=payload.name,
            local_datetime=payload.local_datetime,
            timezone=payload.timezone,
            lat=payload.lat,
            lon=payload.lon,
            place_name=payload.place_name,
            datetime_utc=payload.datetime_utc,
            utc_offset_used=payload.utc_offset_used,
            offset_source=payload.offset_source,
            time_known=payload.time_known,
            gender=payload.gender,
            notes=payload.notes or "",
            ayanamsa_id=payload.ayanamsa_id,
            node_calc=payload.node_calc,
            folder_id=payload.folder_id,
            tag_ids=payload.tag_ids,
            tz_rule_version=payload.tz_rule_version or "tzdata_2024b_v1",
            pre_1906_setting=payload.pre_1906_setting or "local_mean_time",
            time_source=payload.time_source,
        )
        return record
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/kundalis/export")
def export_kundalis_json(
    db: AppDatabase = Depends(get_app_db),
):
    """Exports all saved Kundalis, folders, and tags as JSON."""
    data = db.export_all_json()
    return JSONResponse(
        content=data,
        headers={"Content-Disposition": "attachment; filename=kundali_workbench_export.json"},
    )


@router.post("/kundalis/import", response_model=JSONImportResponse)
def import_kundalis_json(
    payload: Dict[str, Any],
    db: AppDatabase = Depends(get_app_db),
):
    """Imports Kundalis, folders, and tags from JSON idempotently without silent duplicates."""
    res = db.import_json(payload)
    return res


@router.get("/kundalis/default", response_model=KundaliResponse)
def get_default_kundali(
    db: AppDatabase = Depends(get_app_db),
):
    """Retrieves the default personal Kundali profile."""
    record = db.get_default_kundali()
    if not record:
        raise HTTPException(status_code=404, detail="No default kundali configured")
    return record


@router.post("/kundalis/{kundali_id}/set-default")
def set_default_kundali(
    kundali_id: str,
    db: AppDatabase = Depends(get_app_db),
):
    """Sets a Kundali profile as the workbench default."""
    record = db.get_kundali(kundali_id)
    if not record:
        raise HTTPException(status_code=404, detail="Kundali not found")
    db.set_default_kundali(kundali_id)
    return {"status": "success", "default_kundali_id": kundali_id}


@router.get("/kundalis/{kundali_id}", response_model=KundaliResponse)
def get_kundali(
    kundali_id: str,
    db: AppDatabase = Depends(get_app_db),
):
    """Retrieves a single Kundali profile by ID."""
    record = db.get_kundali(kundali_id)
    if not record:
        raise HTTPException(status_code=404, detail="Kundali not found")
    return record


@router.get("/kundalis/{kundali_id}/core")
def get_kundali_core_chart(
    kundali_id: str,
    karaka_scheme: str = Query("7_karakas", description="'7_karakas' or '8_karakas'"),
    gulika_mandi_mode: str = Query("middle", description="'middle', 'start', or 'end'"),
    hora_lagna_mode: str = Query("continuous", description="'continuous' or 'discrete'"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Calculates S1a Core Chart Analysis (Bhavas, Dignity, Special Lagnas, Upagrahas, Karakas)."""
    record = db.get_kundali(kundali_id)
    if not record:
        raise HTTPException(status_code=404, detail="Kundali not found")

    from dateutil import parser as dt_parser
    from src.astro.core_chart import build_core_chart_state
    dt_utc = dt_parser.parse(record["datetime_utc"])

    state = engine.get_state(
        dt=dt_utc,
        lat=record["lat"],
        lon=record["lon"],
        tz="UTC",
        ayanamsa_id=record.get("ayanamsa_id", "lahiri_chitra_paksha"),
        node_calc=record.get("node_calc", "mean_node"),
    )

    core_state = build_core_chart_state(
        dt_utc=state.datetime_utc,
        lat=record["lat"],
        lon=record["lon"],
        state=state,
        karaka_scheme=karaka_scheme,
        gulika_mandi_mode=gulika_mandi_mode,
        hora_lagna_mode=hora_lagna_mode,
    )

    return {
        "kundali_id": kundali_id,
        "name": record["name"],
        "core_chart": core_state.model_dump(),
    }


@router.get("/time/check-ambiguity")
def check_ambiguity_endpoint(
    local_datetime: str = Query(..., description="Local datetime string YYYY-MM-DD HH:MM:SS"),
    timezone: str = Query("Asia/Kolkata", description="IANA timezone identifier"),
    place_name: Optional[str] = Query(None, description="Place name"),
):
    """Checks whether a local datetime is ambiguous (fall-back fold) or non-existent (spring-forward gap)."""
    from dateutil import parser as dt_parser
    from src.astro.time_utils import check_local_time_ambiguity
    try:
        dt = dt_parser.parse(local_datetime.replace("T", " "))
        return check_local_time_ambiguity(dt, timezone, place_name)
    except Exception as e:
        return {"is_ambiguous": False, "is_non_existent": False, "error": str(e)}


@router.patch("/kundalis/{kundali_id}", response_model=KundaliResponse)
@router.put("/kundalis/{kundali_id}", response_model=KundaliResponse)
def update_kundali(
    kundali_id: str,
    payload: KundaliUpdate,
    db: AppDatabase = Depends(get_app_db),
):
    """Updates an existing Kundali profile via PATCH or PUT without client UTC fields."""
    existing = db.get_kundali(kundali_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Kundali not found")

    try:
        updated = db.update_kundali(
            kundali_id=kundali_id,
            name=payload.name,
            local_datetime=payload.local_datetime,
            timezone=payload.timezone,
            lat=payload.lat,
            lon=payload.lon,
            place_name=payload.place_name,
            time_known=payload.time_known,
            gender=payload.gender,
            notes=payload.notes,
            ayanamsa_id=payload.ayanamsa_id,
            node_calc=payload.node_calc,
            folder_id=payload.folder_id,
            tag_ids=payload.tag_ids,
            tz_rule_version=payload.tz_rule_version or existing.get("tz_rule_version", "tzdata_2024b_v1"),
            pre_1906_setting=payload.pre_1906_setting or existing.get("pre_1906_setting", "local_mean_time"),
            time_source=payload.time_source,
        )
        if not updated:
            raise HTTPException(status_code=404, detail="Kundali not found")
        return updated
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/kundalis/{kundali_id}")
def delete_kundali(
    kundali_id: str,
    db: AppDatabase = Depends(get_app_db),
):
    """Deletes a Kundali profile by ID."""
    deleted = db.delete_kundali(kundali_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Kundali not found")
    return {"deleted": True, "id": kundali_id}


@router.post("/kundalis/{kundali_id}/duplicate", response_model=KundaliResponse)
def duplicate_kundali(
    kundali_id: str,
    payload: Optional[DuplicateKundaliRequest] = None,
    db: AppDatabase = Depends(get_app_db),
):
    """Duplicates an existing Kundali under a new ID and optional new name."""
    new_name = payload.new_name if payload else None
    dup = db.duplicate_kundali(kundali_id, new_name=new_name)
    if not dup:
        raise HTTPException(status_code=404, detail="Kundali not found")
    return dup


# -----------------------------------------------------------------------------
# Folders API
# -----------------------------------------------------------------------------

@router.get("/folders", response_model=List[FolderResponse])
def list_folders(db: AppDatabase = Depends(get_app_db)):
    """Lists all organization folders."""
    return db.list_folders()


@router.post("/folders", response_model=FolderResponse, status_code=201)
def create_folder(payload: FolderCreate, db: AppDatabase = Depends(get_app_db)):
    """Creates a new folder."""
    return db.create_folder(name=payload.name, parent_id=payload.parent_id)


@router.delete("/folders/{folder_id}")
def delete_folder(
    folder_id: str,
    cascade: bool = Query(False, description="If True, delete child kundalis. If False, detach them to root."),
    db: AppDatabase = Depends(get_app_db),
):
    """Deletes a folder. If cascade=False (default), child kundalis are detached (retained). If cascade=True, child kundalis are deleted."""
    deleted = db.delete_folder(folder_id, cascade=cascade)
    if not deleted:
        raise HTTPException(status_code=404, detail="Folder not found")
    return {"deleted": True, "id": folder_id, "cascade": cascade}


# -----------------------------------------------------------------------------
# Tags API
# -----------------------------------------------------------------------------

@router.get("/tags", response_model=List[TagResponse])
def list_tags(db: AppDatabase = Depends(get_app_db)):
    """Lists all tags."""
    return db.list_tags()


@router.post("/tags", response_model=TagResponse, status_code=201)
def create_tag(payload: TagCreate, db: AppDatabase = Depends(get_app_db)):
    """Creates a new tag."""
    return db.create_tag(name=payload.name, color=payload.color)


@router.delete("/tags/{tag_id}")
def delete_tag(tag_id: str, db: AppDatabase = Depends(get_app_db)):
    """Deletes a tag by ID."""
    deleted = db.delete_tag(tag_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Tag not found")
    return {"deleted": True, "id": tag_id}


# -----------------------------------------------------------------------------
# Database Hot Backup & Safe Restore
# -----------------------------------------------------------------------------

@router.get("/database/backup")
def backup_database(db: AppDatabase = Depends(get_app_db)):
    """Generates an atomic hot backup of app.db and downloads it."""
    temp_dir = tempfile.gettempdir()
    backup_file = Path(temp_dir) / "app_backup.db"
    db.backup_to_file(backup_file)
    return FileResponse(
        path=str(backup_file),
        filename="app_backup.db",
        media_type="application/x-sqlite3",
    )


@router.post("/database/restore")
async def restore_database(
    file: UploadFile = File(...),
    db: AppDatabase = Depends(get_app_db),
):
    """Restores app.db from an uploaded SQLite backup file with schema safety checks and pre-restore checkpoint."""
    temp_dir = tempfile.gettempdir()
    temp_upload = Path(temp_dir) / f"upload_{file.filename}"

    with open(temp_upload, "wb") as f:
        content = await file.read()
        f.write(content)

    try:
        db.restore_from_file(temp_upload)
        return {"status": "success", "message": "Database restored successfully"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid database backup: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to restore database: {str(e)}")
    finally:
        if temp_upload.exists():
            temp_upload.unlink()
