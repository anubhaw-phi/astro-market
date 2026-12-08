"""FastAPI route: /api/v1/export/markdown"""

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Depends, Response
from dateutil import parser as dt_parser

from src.api.dependencies import get_engine
from src.api.schemas import ExportMarkdownRequest
from src.astro.core import AstroEngine
from src.astro.dasha import get_running_dasha
from src.export.markdown import export_chart_to_markdown, get_markdown_sha256

router = APIRouter(prefix="/api/v1/export", tags=["Export"])

from typing import Optional, List, Dict
from pydantic import BaseModel, Field
from src.storage.app_db import AppDatabase, get_default_app_db_path
from src.export.pdf_service import (
    ChromiumMissingError,
    build_print_document_html,
    generate_pdf_from_html,
)

def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


class ExportPdfRequest(BaseModel):
    kundali_id: str
    preset: str = Field("basic", description="basic | custom | all")
    sections: Optional[List[str]] = None
    chart_style: str = "north_indian"
    lang: str = "en"
    tz: str = "Asia/Kolkata"
    dasha_system: str = "vimshottari"
    dasha_depth: int = 2
    vargas: Optional[List[str]] = None
    varga_methods: Optional[Dict[str, str]] = None
    as_of_date: Optional[str] = None
    partner_kundali_id: Optional[str] = None


@router.post("/pdf")
def export_pdf(
    req: ExportPdfRequest,
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Server-side PDF generation using headless Chromium (Playwright A4)."""
    k = db.get_kundali(req.kundali_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kundali not found")

    partner_k = db.get_kundali(req.partner_kundali_id) if req.partner_kundali_id else None

    try:
        html = build_print_document_html(
            kundali_data=k,
            preset=req.preset,
            sections=req.sections,
            chart_style=req.chart_style,
            lang=req.lang,
            active_tz=req.tz,
            dasha_system=req.dasha_system,
            dasha_depth=req.dasha_depth,
            vargas_requested=req.vargas,
            varga_methods=req.varga_methods,
            as_of_date=req.as_of_date,
            partner_kundali_data=partner_k,
            engine=engine,
        )
        pdf_bytes = generate_pdf_from_html(html)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=kundali_{req.kundali_id}_{req.preset}.pdf",
            },
        )
    except ChromiumMissingError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")


@router.post("/html")
def export_html(
    req: ExportPdfRequest,
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Generates standalone flat paginated HTML for offline reading or browser print."""
    k = db.get_kundali(req.kundali_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kundali not found")

    partner_k = db.get_kundali(req.partner_kundali_id) if req.partner_kundali_id else None

    try:
        html = build_print_document_html(
            kundali_data=k,
            preset=req.preset,
            sections=req.sections,
            chart_style=req.chart_style,
            lang=req.lang,
            active_tz=req.tz,
            dasha_system=req.dasha_system,
            dasha_depth=req.dasha_depth,
            vargas_requested=req.vargas,
            varga_methods=req.varga_methods,
            as_of_date=req.as_of_date,
            partner_kundali_data=partner_k,
            engine=engine,
        )
        return Response(
            content=html,
            media_type="text/html; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename=kundali_{req.kundali_id}_{req.preset}.html",
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"HTML generation failed: {str(e)}")


@router.get("/render/{kundali_id}")
def render_kundali_print_html(
    kundali_id: str,
    preset: str = "basic",
    sections: Optional[str] = None,
    chart_style: str = "north_indian",
    lang: str = "en",
    tz: str = "Asia/Kolkata",
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Directly renders the paginated HTML for the /print/:kundaliId frontend route."""
    k = db.get_kundali(kundali_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kundali not found")

    sec_list = [s.strip() for s in sections.split(",")] if sections else None

    html = build_print_document_html(
        kundali_data=k,
        preset=preset,
        sections=sec_list,
        chart_style=chart_style,
        lang=lang,
        active_tz=tz,
        engine=engine,
    )
    return Response(content=html, media_type="text/html; charset=utf-8")

@router.post("/markdown")
def export_markdown(
    req: ExportMarkdownRequest,
    engine: AstroEngine = Depends(get_engine),
):
    """Generates a deterministic Markdown report with YAML frontmatter.
    
    If ?lang=hi, includes Hindi names in an extra table column while keeping numeric values in English digits.
    """
    try:
        dt = dt_parser.parse(req.datetime_str)
        state = engine.get_state(
            dt=dt,
            lat=req.latitude,
            lon=req.longitude,
            tz=req.timezone,
            altitude=req.altitude,
            ayanamsa_id=req.ayanamsa_id,
            node_calc=req.node_calc,
            rahu_ketu_drishti=req.rahu_ketu_drishti,
        )

        moon_lon = state.grahas["moon"].sidereal_lon
        running_dasha = get_running_dasha(
            birth_dt_utc=state.datetime_utc,
            moon_sidereal_lon=moon_lon,
            target_dt_utc=state.datetime_utc,
        )

        as_of_dt = dt_parser.parse(req.as_of_datetime) if req.as_of_datetime else None
        if req.preset == "llm_context":
            from src.astro.audit_export_service import build_full_audit_markdown
            md_content = build_full_audit_markdown(
                chart_name=req.name or "Kundali",
                place_name=req.place_name or "",
                chart_state=state,
                dt_utc=state.datetime_utc,
                lat=req.latitude,
                lon=req.longitude,
                target_dt_utc=as_of_dt or datetime.now(timezone.utc),
                active_tz=getattr(req, "display_timezone", None) or req.timezone,
                ayanamsa_id=req.ayanamsa_id,
                node_calc=req.node_calc,
                engine=engine,
            )
        else:
            include_hindi = ("hi" in req.lang.lower())
            md_content = export_chart_to_markdown(
                state=state,
                running_dasha=running_dasha,
                include_hindi=include_hindi,
                node_calc=req.node_calc,
                karaka_scheme=req.karaka_scheme,
                gulika_mandi_mode=req.gulika_mandi_mode,
                hora_lagna_mode=req.hora_lagna_mode,
                dasha_level=req.dasha_level,
                as_of_dt_utc=as_of_dt,
                name=req.name,
                place_name=req.place_name,
                sex=req.sex,
                profile=req.profile,
                lang=req.lang,
                include_validation_tags=req.include_validation_tags,
            )
        content_hash = get_markdown_sha256(md_content)

        return Response(
            content=md_content,
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename=astro_report_{state.datetime_utc.strftime('%Y%m%d%H%M%S')}.md",
                "X-Deterministic-SHA256": content_hash,
            },
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
