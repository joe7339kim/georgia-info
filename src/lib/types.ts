export type StatusColor = "green" | "yellow" | "red" | "blue" | "purple";

export type Category = "restaurant" | "school" | "hospital";

export interface ViolationDetail {
  code: string;
  points_deducted: number;
  is_critical: boolean;
  is_repeat?: boolean;
  title_en: string;
  title_ko: string;
  comment_en: string;
  comment_ko: string;
}

export interface InspectionRecord {
  date: string;
  score: number;
  grade: string;
  inspection_type?: string;
  violation_count?: number;
  summary_ko?: string;
  summary_en?: string;
  violations?: Array<ViolationDetail | string>;
}

export type Place = {
  id: string;
  category: Category;
  category_label: string;
  city: string;
  city_ko: string;
  county: string;
  en_name: string;
  ko_name: string;
  address: string;
  phone?: string;
  permit_number?: string;
  report_url?: string;
  avg_score?: number | null;
  inspection_count?: number;
  has_recent_fail?: boolean;
  latest_violations_summary?: string[];
  prev_score?: number;
  prev_date?: string;
  google_rating?: number;
  google_review_count?: number;
  google_place_id?: string;
  google_checked_date?: string;
  score_or_grade: string;
  score_or_grade_en?: string;
  status_color: StatusColor;
  updated_date: string;
  raw_details?: string;
  ai_summary: {
    one_line: string;
    detailed_report: string;
    tip: string;
  };
};
