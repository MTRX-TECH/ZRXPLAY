export type UserRole = "super_admin" | "host";

export type ArchetypeId =
  | "luck_speed"
  | "sabotage"
  | "race"
  | "strategy_defense"
  | "economy_idle"
  | "mystery_escape"
  | "survival_challenge"
  | "space_expedition"
  | "last_player_standing"
  | "team_quest";

export interface UserProfile {
  display_name: string;
  organization?: string | null;
  avatar_url?: string | null;
  bio?: string | null;
  preferred_language: string;
}

export interface User {
  id: string;
  email: string;
  role: UserRole;
  status: string;
  email_verified: boolean;
  profile?: UserProfile | null;
}

export interface QuestionOption {
  id?: string;
  option_code: string;
  option_text: string;
  is_correct: boolean;
  order_index?: number;
}

export interface Question {
  id: string;
  order_index: number;
  question_type: "multiple_choice" | "true_false";
  question_text: string;
  explanation?: string | null;
  timer_seconds: number;
  points: number;
  options: QuestionOption[];
}

export interface Quiz {
  id: string;
  host_id: string;
  title: string;
  description?: string | null;
  subject: string;
  category: string;
  difficulty: "easy" | "medium" | "hard";
  language: string;
  visibility: "private" | "unlisted";
  status: "draft" | "published" | "archived";
  default_timer_seconds: number;
  default_points: number;
  current_version_number: number;
  question_count: number;
  questions?: Question[];
  updated_at: string;
}

export interface AvatarConfig {
  base_character: string;
  skin_tone: string;
  face_shape: string;
  eyes: string;
  eyebrows: string;
  mouth: string;
  hairstyle: string;
  hair_color: string;
  clothing: string;
  clothing_color: string;
  headwear: string;
  accessories: string;
  background: string;
  expression: string;
  [key: string]: string;
}

export interface AvatarAssetItem {
  id: string;
  asset_id: string;
  category: string;
  display_name: string;
  layer: number;
  rarity: "common" | "uncommon" | "rare" | "legendary";
  collection_id?: string | null;
  version: number;
}

export interface AvatarPresetItem {
  id: string;
  preset_id: string;
  display_name: string;
  configuration: AvatarConfig;
}

export interface LeaderboardEntry {
  participant_id: string;
  display_name: string;
  educational_score: number;
  game_score: number;
  final_score: number;
  correct_count: number;
  total_response_time_ms: number;
  is_connected: boolean;
  rank: number;
  avatar?: AvatarConfig;
}

export interface HostQuestionView {
  round_id: string;
  question_index: number;
  question_number: number;
  total_questions: number;
  question_id: string;
  question_type: string;
  question_text: string;
  options: { code: string; text: string }[];
  correct_option_code: string;
  explanation?: string | null;
  timer_seconds: number;
  deadline_at: string;
}

export interface HostRoomView {
  id: string;
  pin_code: string;
  quiz_id: string;
  quiz_title: string;
  total_questions: number;
  archetype: ArchetypeId;
  status: string;
  max_players: number;
  current_question_index: number;
  participants: {
    id: string;
    display_name: string;
    is_connected: boolean;
    joined_at: string;
    avatar?: AvatarConfig;
  }[];
  participant_count: number;
  current_question: HostQuestionView | null;
  question_stats: {
    submitted_count: number;
    total_players: number;
    correct_count: number;
    incorrect_count: number;
    option_counts: Record<string, number>;
  } | null;
  leaderboard: LeaderboardEntry[];
}

export interface PlayerQuestionView {
  round_id: string;
  question_id: string;
  question_number: number;
  total_questions: number;
  available_option_codes: string[];
  deadline_at: string;
}

export interface GuestRoomState {
  room_id: string;
  participant_id: string;
  display_name: string;
  archetype: ArchetypeId;
  room_status: string;
  avatar?: AvatarConfig;
  personal_state: Record<string, any>;
  current_question: PlayerQuestionView | null;
  already_submitted: boolean;
  personal_summary?: {
    educational_score: number;
    game_score: number;
    final_score: number;
    correct_count: number;
    total_questions: number;
  } | null;
  guest_token?: string;
}
