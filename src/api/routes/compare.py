"""FastAPI route: /api/v1/kundalis/compare (Human Extras Step 4).

Compares two charts: dual wheel mapping, inter-chart Parashari aspects,
and mutual house placements. Purely descriptive, zero verdicts or scores.
"""

from datetime import timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from dateutil import parser as dt_parser

from src.api.dependencies import get_engine
from src.astro.core import AstroEngine
from src.astro.compare import (
    compare_two_charts,
    ChartCompareResult,
)
from src.storage.app_db import AppDatabase, get_default_app_db_path


router = APIRouter(prefix="/api/v1", tags=["compare"])


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


class CompareKundalisRequest(BaseModel):
    kundali_a_id: str = Field(..., description="ID of primary Kundali (Chart A)")
    kundali_b_id: str = Field(..., description="ID of secondary Kundali (Chart B)")
    rahu_ketu_drishti: bool = Field(False, description="Enable 5th/9th drishti for Rahu and Ketu [?]")
    orb: float = Field(3.2, description="Degree-based aspect orb threshold")


@router.get("/kundalis/compare", response_model=ChartCompareResult)
@router.get("/compare", response_model=ChartCompareResult)
def compare_kundalis_get(
    kundali_a: str = Query(..., description="ID of first Kundali (Chart A)"),
    kundali_b: str = Query(..., description="ID of second Kundali (Chart B)"),
    rahu_ketu_drishti: bool = Query(False, description="Include 5th/9th drishti for Rahu/Ketu [?]"),
    orb: float = Query(3.2, description="Orb for degree-based aspects"),
    as_of: Optional[str] = Query(None, description="As-of evaluation ISO datetime for transits & dashas"),
    year: Optional[int] = Query(None, description="Solar return target year for Varshaphal"),
    diff_only: bool = Query(False, description="Filter comparison rows to show differences only"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Compares two saved Kundalis, computing mutual house placements, Parashari drishti, and dual wheel."""
    rk_drishti = rahu_ketu_drishti.default if hasattr(rahu_ketu_drishti, "default") else bool(rahu_ketu_drishti)
    orb_val = float(orb.default) if hasattr(orb, "default") else float(orb)
    as_of_val = as_of.default if hasattr(as_of, "default") else as_of
    year_val = year.default if hasattr(year, "default") else year
    diff_only_val = diff_only.default if hasattr(diff_only, "default") else bool(diff_only)

    ka = db.get_kundali(kundali_a)
    if not ka:
        raise HTTPException(status_code=404, detail=f"Kundali A not found: {kundali_a}")
    kb = db.get_kundali(kundali_b)
    if not kb:
        raise HTTPException(status_code=404, detail=f"Kundali B not found: {kundali_b}")

    # Compute AstroState for Chart A
    if ka.get("datetime_utc"):
        dt_a_utc = dt_parser.parse(ka["datetime_utc"])
    else:
        dt_a_utc = dt_parser.parse(ka["local_datetime"])
    if dt_a_utc.tzinfo is None:
        dt_a_utc = dt_a_utc.replace(tzinfo=timezone.utc)
    st_a = engine.get_state(
        dt=dt_a_utc,
        lat=ka["lat"],
        lon=ka["lon"],
        tz=ka["timezone"],
        ayanamsa_id=ka.get("ayanamsa_id", "lahiri_chitra_paksha"),
        node_calc=ka.get("node_calc", "mean_node"),
    )

    # Compute AstroState for Chart B
    if kb.get("datetime_utc"):
        dt_b_utc = dt_parser.parse(kb["datetime_utc"])
    else:
        dt_b_utc = dt_parser.parse(kb["local_datetime"])
    if dt_b_utc.tzinfo is None:
        dt_b_utc = dt_b_utc.replace(tzinfo=timezone.utc)
    st_b = engine.get_state(
        dt=dt_b_utc,
        lat=kb["lat"],
        lon=kb["lon"],
        tz=kb["timezone"],
        ayanamsa_id=kb.get("ayanamsa_id", "lahiri_chitra_paksha"),
        node_calc=kb.get("node_calc", "mean_node"),
    )

    result = compare_two_charts(
        chart_a=st_a,
        chart_b=st_b,
        chart_a_label=ka["name"],
        chart_b_label=kb["name"],
        rahu_ketu_drishti=rk_drishti,
        orb=orb_val,
        dt_a_utc=dt_a_utc,
        dt_b_utc=dt_b_utc,
        lat_a=ka["lat"],
        lon_a=ka["lon"],
        lat_b=kb["lat"],
        lon_b=kb["lon"],
        tz_a=ka.get("timezone", "Asia/Kolkata"),
        tz_b=kb.get("timezone", "Asia/Kolkata"),
        as_of=as_of_val,
        varsha_year=year_val,
    )

    if diff_only_val and result.groups:
        for grp in result.groups:
            grp.rows = [r for r in grp.rows if r.is_diff]

    from src.export.markdown import export_comparison_to_markdown
    result.markdown_full = export_comparison_to_markdown(
        comp_res=result,
        chart_a_label=ka["name"],
        chart_b_label=kb["name"],
        chart_a_meta=ka,
        chart_b_meta=kb,
        share_profile=False,
        state_a=st_a,
        state_b=st_b,
    )
    result.markdown_share = export_comparison_to_markdown(
        comp_res=result,
        chart_a_label=ka["name"],
        chart_b_label=kb["name"],
        chart_a_meta=ka,
        chart_b_meta=kb,
        share_profile=True,
        state_a=st_a,
        state_b=st_b,
    )

    result.markdown_reading = export_comparison_to_markdown(
        comp_res=result,
        chart_a_label=ka["name"],
        chart_b_label=kb["name"],
        chart_a_meta=ka,
        chart_b_meta=kb,
        share_profile=False,
        state_a=st_a,
        state_b=st_b,
        export_profile="reading",
    )
    result.markdown_reading_share = export_comparison_to_markdown(
        comp_res=result,
        chart_a_label=ka["name"],
        chart_b_label=kb["name"],
        chart_a_meta=ka,
        chart_b_meta=kb,
        share_profile=True,
        state_a=st_a,
        state_b=st_b,
        export_profile="reading",
    )

    return result


@router.get("/kundalis/compare/markdown")
@router.get("/compare/markdown")
def compare_kundalis_markdown(
    kundali_a: str = Query(..., description="ID of first Kundali (Chart A)"),
    kundali_b: str = Query(..., description="ID of second Kundali (Chart B)"),
    share: bool = Query(False, description="Use SHARE profile (anonymized: no names, rounded coords, no places)"),
    profile: str = Query("full", description="Export profile: full | reading | custom"),
    groups: Optional[str] = Query(None, description="Comma-separated group names for custom profile"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Returns deterministic Markdown export for comparing two charts."""
    from fastapi import Response
    from src.export.markdown import get_markdown_sha256, export_comparison_to_markdown
    res = compare_kundalis_get(kundali_a=kundali_a, kundali_b=kundali_b, db=db, engine=engine)
    p_norm = (profile or "full").lower().strip()
    if p_norm == "reading":
        md_text = res.markdown_reading_share if share else res.markdown_reading
    elif p_norm == "custom":
        ka = db.get_kundali(kundali_a)
        kb = db.get_kundali(kundali_b)
        group_list = [g.strip() for g in groups.split(",")] if groups else None
        md_text = export_comparison_to_markdown(
            comp_res=res,
            chart_a_label=ka["name"] if ka else "Chart A",
            chart_b_label=kb["name"] if kb else "Chart B",
            chart_a_meta=ka,
            chart_b_meta=kb,
            share_profile=share,
            state_a=getattr(res, "chart_a_state", None),
            state_b=getattr(res, "chart_b_state", None),
            export_profile="custom",
            custom_groups=group_list,
        )
    else:
        md_text = res.markdown_share if share else res.markdown_full

    content_hash = get_markdown_sha256(md_text or "")
    filename = f"compare_{kundali_a}_{kundali_b}_{p_norm}_{'share' if share else 'full'}.md"
    return Response(
        content=md_text or "",
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "X-Deterministic-SHA256": content_hash,
        },
    )


@router.get("/kundalis/compare/pdf")
@router.get("/compare/pdf")
def compare_kundalis_pdf(
    kundali_a: str = Query(..., description="ID of first Kundali (Chart A)"),
    kundali_b: str = Query(..., description="ID of second Kundali (Chart B)"),
    share: bool = Query(False, description="Use SHARE profile (anonymized)"),
    profile: str = Query("reading", description="Export profile: reading | full | custom"),
    groups: Optional[str] = Query(None, description="Comma-separated group names for custom profile"),
    varga: str = Query("D1", description="Selected divisional chart (e.g. D1, D9)"),
    as_of: Optional[str] = Query(None, description="As-of evaluation ISO datetime"),
    chart_style: str = Query("north_indian", description="Chart style: north_indian | south_indian"),
    lang: str = Query("en", description="Language: en | hi"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Returns downloadable paginated A4 PDF for chart comparison."""
    from fastapi import Response
    from src.export.pdf_service import (
        ChromiumMissingError,
        build_compare_document_html,
        generate_pdf_from_html,
    )

    ka = db.get_kundali(kundali_a)
    if not ka:
        raise HTTPException(status_code=404, detail=f"Kundali A not found: {kundali_a}")
    kb = db.get_kundali(kundali_b)
    if not kb:
        raise HTTPException(status_code=404, detail=f"Kundali B not found: {kundali_b}")

    res = compare_kundalis_get(
        kundali_a=kundali_a,
        kundali_b=kundali_b,
        as_of=as_of,
        db=db,
        engine=engine,
    )

    p_norm = (profile or "reading").lower().strip()
    group_list = [g.strip() for g in groups.split(",")] if groups else None

    html = build_compare_document_html(
        comp_res=res,
        chart_a_label=ka["name"] if ka else "Chart A",
        chart_b_label=kb["name"] if kb else "Chart B",
        chart_a_meta=ka,
        chart_b_meta=kb,
        chart_style=chart_style,
        lang=lang,
        export_profile=p_norm,
        custom_groups=group_list,
        share_profile=share,
        selected_varga=varga,
    )

    if share:
        metadata = {
            "title": "Descriptive comparison; no compatibility score",
            "author": "Antigravity Astro Engine (SHARE Profile)",
            "subject": "Comparative Synastry Analysis (Anonymized)",
        }
    else:
        name_a = ka["name"] if ka else "Chart A"
        name_b = kb["name"] if kb else "Chart B"
        metadata = {
            "title": f"Descriptive comparison: {name_a} vs {name_b}",
            "author": f"{name_a} & {name_b}",
            "subject": "Comparative Synastry Analysis",
        }

    try:
        pdf_bytes = generate_pdf_from_html(
            html_content=html,
            prefix="compare_pdf",
            save_screenshots=True,
            metadata=metadata,
        )
    except ChromiumMissingError as e:
        raise HTTPException(status_code=503, detail=str(e))

    filename = f"compare_{kundali_a}_{kundali_b}_{p_norm}_{'share' if share else 'full'}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
        },
    )


@router.post("/kundalis/compare", response_model=ChartCompareResult)
@router.post("/compare", response_model=ChartCompareResult)
def compare_kundalis_post(
    req: CompareKundalisRequest,
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """POST endpoint for comparing two saved Kundalis."""
    return compare_kundalis_get(
        kundali_a=req.kundali_a_id,
        kundali_b=req.kundali_b_id,
        rahu_ketu_drishti=req.rahu_ketu_drishti,
        orb=req.orb,
        db=db,
        engine=engine,
    )
