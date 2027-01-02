export type Aspect = '16:9' | '3:4' | '9:16';
export type ShotKind = 'stock-hud' | 'product-focus' | 'data-causal' | 'breath';
export type TransitionKind = 'cut' | 'light-sweep' | 'push-through' | 'cross-dissolve';
export type ProductSource = 'playwright' | 'vhs' | 'local-capture';
export type ReviewStatus = '候选' | '试用' | '弃用' | 'pending';

export type Box = {x: number; y: number; w: number; h: number};

export type LibraryRecord = {
  visual_query: string;
  motion_prompt_ids: string[];
  creative_methods: string[];
  review_status: ReviewStatus;
};

export type HudSpec = {
  label: string;
  metric?: string;
  opacity?: number;
  box: Box;
};

export type FocusSpec = {
  crop: [number, number, number, number];
  highlight?: boolean;
};

export type HybridShot = {
  id: string;
  study_id?: string;
  motion_id?: string;
  kind: ShotKind;
  duration_ms: number;
  src?: string;
  source?: ProductSource;
  overlay_text?: string;
  hud?: HudSpec;
  focus?: FocusSpec;
  component?: string;
  evidence?: Evidence;
  transition?: TransitionKind;
  caption?: string;
};

export type HybridPlan = {
  schema_version: 1;
  title: string;
  aspect: Aspect;
  library: LibraryRecord;
  shots: HybridShot[];
};

export const SHOT_KINDS: ShotKind[] = ['stock-hud', 'product-focus', 'data-causal', 'breath'];
export const TRANSITIONS: TransitionKind[] = ['cut', 'light-sweep', 'push-through', 'cross-dissolve'];

export type Evidence = {
  source: string;
  demo?: boolean;
  unit?: string;
  bars?: Array<{label: string; value: number}>;
  nodes?: string[];
  edges?: Array<[string, string]>;
};
