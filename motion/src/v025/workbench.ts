import type {FC} from 'react';

export type Unit = {
  id: string; label: string; from: number; duration: number;
  component: FC<Record<string, unknown>>;
  props: Record<string, unknown>;
  schema: Array<Record<string, unknown>>;
};

export type Track = {from: number; duration: number};

// Generate the optional upstream workbench manifest from the actual film clock.
export function makeWorkbench(options: {
  name: string; width: number; height: number; fps: number; total: number;
  original: FC<Record<string, unknown>>; background: string;
  shots: Unit[]; captions?: Unit[]; transitions?: Unit[];
  sfx?: Array<Track & {src: string; volume: number}>;
}) {
  const {total, width, height, fps, shots, captions = [], transitions = [], sfx = []} = options;
  if (![total,width,height,fps].every(v=>Number.isInteger(v) && v>0)) throw Error('Invalid film clock');
  const ids = new Set<string>();
  for (const unit of [...shots,...captions,...transitions]) {
    if (!unit.id || ids.has(unit.id)) throw Error('Duplicate or missing clip id');
    ids.add(unit.id);
  }
  for (const c of [...shots,...captions,...transitions,...sfx]) {
    if (!Number.isInteger(c.from) || !Number.isInteger(c.duration) ||
        c.from < 0 || c.duration <= 0 || c.from+c.duration>total) throw Error('Clip out of bounds');
  }
  return {...options, transitions, captions, sfx, order:['transitions','captions','overlays'] as const};
}
