import type {Matrix} from './selection';

export type Strategy = {
  algorithm: 'V3' | 'flat' | 'pindou' | 'pindou_refine';
  fit: 'pad' | 'crop';
  subject_scale: number;
};

export type ConversionSettings = Strategy & {
  size: number;
  colors: number | null;
  adjustments?: {brightness: number; contrast: number; crop?: number[]};
};

export type Version = {
  id: string;
  project: string;
  kind: string;
  parent: string | null;
  source?: string;
  role?: 'reference' | 'artwork' | 'blindbox';
  matrix?: Matrix;
  strategy?: Strategy & {colors?: number | null};
  palette?: {max_colors?: number | null};
  title?: string;
  pending_artwork_edit?: boolean;
  sample?: boolean;
  board?: {margin_cells?: number};
  artwork_check?: {status: 'checked'; issue: string | null} | {status: 'unavailable'};
  run_id?: string;
  redraw_of?: string;
};

export type BlindBoxCategory = {key: string; label: string; gallery: number};

export type BlindBoxCatalog = {
  categories: BlindBoxCategory[];
  sizes: number[];
  styles: {key: string; label: string}[];
  complexities: {value: number; label: string; colors: number}[];
  defaults: {size: number; colors: number; style: string; complexity: number};
  providers: string[];
  gallery_entries: number;
  builtin_entries: number;
  user_entries: number;
};

export type BlindBoxDraw = {
  id: string;
  signature: string;
  title: string;
  category: string;
  category_label: string;
  provider: 'procedural' | 'gallery';
  style: string;
  style_label: string;
  complexity: number;
  complexity_label: string;
  seed: number;
  size: number;
  max_colors: number | null;
  palette: {id: string; hex: string; name: string}[];
  stats: {colors: number; beads: number; fill: number};
  preview_url: string;
};

export type Color = {id: string; name: string; hex: string};

type Status = 'queued' | 'running' | 'needs_input' | 'ready' | 'failed';
export type Review = {
  pattern_version_id: string;
  issues: {code: string; side?: string; count?: number}[];
};

export type Run = Partial<Review> & {
  id: string;
  status: Status;
  stage: string;
  question?: string;
  question_id?: string;
  error?: {message: string};
};

export async function api<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  const options: RequestInit = body instanceof FormData
    ? {method: 'POST', body}
    : body ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)} : {};
  const response = await fetch('/api' + path, {...options, signal});
  if (!response.ok) {
    const failure = await response.json();
    throw new Error(typeof failure.detail === 'string' ? failure.detail : '请求失败，请检查输入后重试。');
  }
  return response.json();
}
