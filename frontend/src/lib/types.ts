export interface RaceDate {
  race_date: string;
}

export interface RaceSummary {
  race_id: string;
  race_name: string;
  race_number: number;
  course_cd: string;
  course_name: string;
  start_time: string;
  track_type: string;
  distance: number;
  track_condition: string;
  weather: string;
  grade: string;
  starter_count: number;
}

export interface RaceEntry {
  bracket_number: number;
  horse_number: number;
  horse_name: string;
  sex: string;
  age: number;
  jockey_name: string;
  trainer_name: string;
  impost_weight: number;
  body_weight: number | null;
  weight_diff: string;
  odds: number | null;
  popularity: number | null;
}

export interface RaceDetail {
  race_id: string;
  race_name: string;
  race_number: number;
  race_date: string;
  course_name: string;
  track_type: string;
  distance: number;
  track_condition: string;
  weather: string;
  grade: string;
  starter_count: number;
  entries: RaceEntry[];
}
