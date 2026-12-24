export type StatusColor = "green" | "yellow" | "blue" | "purple";

export type Category = "restaurant" | "school" | "hospital";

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
  score_or_grade: string;
  status_color: StatusColor;
  updated_date: string;
  raw_details: string;
  ai_summary: {
    one_line: string;
    detailed_report: string;
    tip: string;
  };
};
