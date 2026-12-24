export interface AdminCredentials { username: string; password: string; expires_at: string }

export interface User {
  user_id: string; name: string; username?: string; email?: string; phone?: string; notes?: string;
  is_active: boolean; created_at: string; last_login?: string; total_sessions: number;
  total_downloads: number; user_type?: string;
}
export interface CreatedUser { user_id: string; name: string; username: string; password: string }

export interface Session {
  session_id: string; user_id: string; user_name: string; session_type: string; start_time: string;
  end_time?: string; status: string; message_count: number; has_report: boolean;
}
export interface Message { role: 'user' | 'assistant'; content: string; timestamp?: string; tags?: string[] }
export interface Analysis {
  underlying_cause: string; conversation_summary: string; aggregated_therapy_tags: string[];
  xai_summary: string; fallback: boolean;
}
export interface Safety { flagged: boolean; category: string; first_flagged_at: string }
export interface SessionDetail {
  session_id: string; session_type: string; status: string; start_time: string; end_time?: string;
  messages: Message[]; analysis: Analysis | null; has_report: boolean; safety: Safety | null;
}
export interface Reply { bot_response: string; crisis: boolean; safe_mode: boolean }

export interface DashboardStats {
  total_users: number; active_users: number; total_sessions: number; active_sessions: number;
  total_reports_generated: number; total_downloads: number; sessions_today: number;
  new_users_this_week: number; average_session_duration: number;
  most_active_users: { user_id: string; user_name: string; session_count: number }[];
}
export interface ActivityLog {
  activity_id: string; user_id: string; user_name: string; activity_type: string;
  description: string; timestamp: string;
}
export interface Alert {
  session_id: string; user_id: string; user_name: string; session_type: string;
  start_time: string; status: string; safety: Safety;
}
export interface UserHistory { user_id: string; user_name: string; sessions: Session[]; total_sessions: number; total_downloads: number }
export interface Health { status: 'healthy' | 'degraded' | 'unhealthy'; services: Record<string, boolean> }
