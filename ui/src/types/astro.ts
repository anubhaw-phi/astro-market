export interface GrahaState {
  planet: string;
  tropical_lon: number;
  ayanamsa_value: number;
  sidereal_lon: number;
  rashi: number;
  degree: number;
  deg_dms: string;
  nakshatra: number;
  pada: number;
  speed: number;
  retrograde: boolean;
  combust: boolean;
  vargottama: boolean;
  declination: number;
  latitude: number;
  sun_elongation: number;
  moon_illumination: number;
  rashi_lord: string;
  nakshatra_lord: string;
  house: number;
  house_from_lagna_refs: Record<string, number>;
  house_from_moon_refs: Record<string, number>;
}

export interface BhavaState {
  house: number;
  rashi: number;
  degree: number;
  lord: string;
  occupants: string[];
}

export interface PanchangaState {
  vara_idx: number;
  vara_name: string;
  tithi_idx: number;
  tithi_name: string;
  tithi_paksha: string;
  tithi_fraction: number;
  yoga_idx: number;
  yoga_name: string;
  karana_idx: number;
  karana_name: string;
}

export interface DrishtiAspect {
  aspecting_graha: string;
  target_type: string;
  target: string;
  aspect_type_sign: string;
  aspect_type_degree?: string | null;
  angular_separation: number;
  orb_degrees: number;
  is_applying: boolean;
}

export interface PairState {
  planet1: string;
  planet2: string;
  angular_separation: number;
  same_rashi: boolean;
  same_nakshatra: boolean;
  house_distance: number;
  aspect_type_sign: string;
  aspect_type_degree: string;
  is_applying: boolean;
}

export interface AstroState {
  datetime_utc: string;
  datetime_local: string;
  latitude: number;
  longitude: number;
  altitude: number;
  timezone: string;
  ayanamsa_id: string;
  ayanamsa_value: number;
  ephemeris_mode: string;
  engine_version: string;
  ascendant_tropical: number;
  ascendant_sidereal: number;
  ascendant_rashi: number;
  ascendant_degree: number;
  ascendant_deg_dms: string;
  ascendant_nakshatra: number;
  ascendant_pada: number;
  grahas: Record<string, GrahaState>;
  bhavas: BhavaState[];
  panchanga: PanchangaState;
  drishtis: DrishtiAspect[];
  pairs: PairState[];
}

export interface RunningDasha {
  target_dt_utc: string;
  mahadasha_lord: string;
  mahadasha_start: string;
  mahadasha_end: string;
  antardasha_lord: string;
  antardasha_start: string;
  antardasha_end: string;
  pratyantardasha_lord: string;
  pratyantardasha_start: string;
  pratyantardasha_end: string;
  year_length_days: number;
}

export interface DetailedBhava {
  house: number;
  rashi: number;
  rashi_name: string;
  cusp_degree: number;
  cusp_dms: string;
  lord: string;
  occupants: string[];
  aspects_received: string[];
  karakas: string[];
}

export interface GrahaDignity {
  planet: string;
  rashi: number;
  rashi_lord: string;
  natural_relationship: string;
  temporal_relationship: string;
  panchadha_relationship: string;
  dignity: string;
  dignity_score: number;
}

export interface SpecialLagnaItem {
  name: string;
  symbol: string;
  sidereal_lon: number;
  rashi: number;
  degree: number;
  deg_dms: string;
  rashi_lord: string;
  source_citation: string;
}

export interface UpagrahaItem {
  name: string;
  symbol: string;
  sidereal_lon: number;
  rashi: number;
  degree: number;
  deg_dms: string;
  rashi_lord: string;
  source_citation: string;
}

export interface KarakaAssignment {
  symbol: string;
  name: string;
  signification: string;
  planet: string;
  degree_in_rashi: number;
  deg_dms: string;
}

export interface KarakasResult {
  active_scheme: string;
  assignments: KarakaAssignment[];
  sthira_karakas: Record<string, string>;
  naisargika_karakas: Record<string, string>;
  tie_broken: boolean;
  tie_break_notes?: string | null;
}

export interface CoreChartState {
  bhavas: DetailedBhava[];
  dignities: Record<string, GrahaDignity>;
  special_lagnas: {
    hora_lagna_mode: string;
    items: Record<string, SpecialLagnaItem>;
  };
  upagrahas: {
    gulika_mandi_mode: string;
    items: Record<string, UpagrahaItem>;
  };
  karakas_7: KarakasResult;
  karakas_8: KarakasResult;
  active_karaka_scheme: string;
  gulika_mandi_mode: string;
  hora_lagna_mode: string;
}

export interface ChartResponse {
  state: AstroState;
  running_dasha: RunningDasha;
  core_chart?: CoreChartState;
}


export interface ReferenceChartItem {
  chart: {
    id: string;
    name: string;
    datetime_utc: string;
    datetime_local_doc: string;
    timezone_doc: string;
    latitude: number;
    longitude: number;
    time_confidence: string;
    source: string;
    historical_tz_notes: string;
  };
  ascendant_rashi: number;
  ascendant_deg_dms: string;
  moon_rashi: number;
  moon_nakshatra: number;
  sun_rashi: number;
}

export interface AstroEventItem {
  event_id: string;
  datetime_utc: string;
  year: number;
  event_type: string;
  body_primary: string;
  body_secondary?: string | null;
  value_from?: string | null;
  value_to?: string | null;
  is_india_visible: boolean;
  eclipse_type?: string | null;
  ayanamsa_id: string;
  ephemeris_mode: string;
  details: string;
}
