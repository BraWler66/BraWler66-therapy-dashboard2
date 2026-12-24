import type { Analysis } from './types';
import { request } from './api';

/** The backend's immersive session steps, in the order a visit uses them. */
export interface Turn { said: string; reply: string; crisis: boolean; safe_mode: boolean; ended: boolean; audio?: ArrayBuffer }
export interface Offer { crisis: boolean; simulation_available: boolean; simulation_type: string; reason: string }
export interface Question { question: string; choices: string[] }
export interface Result { final_score: number; outcome: 'relieved_calm' | 'normal' | 'doctor_referral' }

const post = <T>(path: string, body: object) => request.post<T>(path, body).then((r) => r.data);

type Json = { transcription?: string; response?: string; crisis?: boolean; safe_mode?: boolean; session_ended?: boolean };
const asTurn = (r: Json, said: string): Turn => ({
  said: r.transcription || said, reply: r.response || '', crisis: !!r.crisis, safe_mode: !!r.safe_mode, ended: !!r.session_ended,
});

export const shore = {
  say: async (session_id: string, user_message: string) =>
    asTurn(await post<Json>('/conversation/respond', { session_id, user_message }), user_message),

  /** Speech in, speech out. The server answers with JSON when it has no voice. */
  speak: async (session_id: string, audio: Blob): Promise<Turn> => {
    const form = new FormData();
    form.append('session_id', session_id);
    form.append('audio', audio, audio.type.includes('mp4') ? 'voice.mp4' : 'voice.webm');
    // An error also arrives as bytes here; api.ts turns it back into JSON
    const r = await request.post<ArrayBuffer>('/conversation/complete', form, { responseType: 'arraybuffer' });
    if (!String(r.headers['content-type']).startsWith('audio/')) {
      return asTurn(JSON.parse(new TextDecoder().decode(r.data)), '');
    }
    return {
      said: decodeURIComponent(r.headers['x-transcription'] || ''),
      reply: decodeURIComponent(r.headers['x-response-text'] || ''),
      crisis: r.headers['x-crisis'] === 'true', safe_mode: false, ended: false, audio: r.data,
    };
  },
  async analyze(session_id: string) {
    await post('/analysis/tag-conversation', { session_id });
    return (await post<{ analysis: Analysis }>('/analysis/analyze', { session_id })).analysis;
  },
  offer: (session_id: string) => post<Offer>('/simulation/select', { session_id }),
  answer: (session_id: string, yes: boolean) =>
    post<{ accepted: boolean; duration_minutes?: number }>('/simulation/confirm', { session_id, decision: yes ? 'OK' : 'No' }),
  finishBreathing: (session_id: string) => post('/simulation/complete', { session_id }),
  questions: () => request.get<Question[]>('/questionnaire').then((r) => r.data),
  score: (session_id: string, answers: string[]) => post<Result>('/questionnaire/submit', { session_id, answers }),
  report: (session_id: string) => post('/report/generate', { session_id }),
};
