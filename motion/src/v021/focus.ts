// Clip-local milliseconds. The target is measured on the prepared (cropped) frame.
export type Cue = {at: number[]; rect: number[]; zoom: number};

export function camera(cues: Cue[], ms: number) {
  const cue = cues.find(({at}) => ms >= at[0] && ms < at[3]);
  if (!cue) return null;
  const [enter, hold, release, exit] = cue.at;
  const t = Math.min(1, (ms - enter) / (hold - enter), (exit - ms) / (exit - release));
  const strength = t * t * (3 - 2 * t);
  const scale = 1 + (cue.zoom - 1) * strength;
  const [x, y, w, h] = cue.rect.map(n => n / 100);
  // Interpolate toward a clamped final viewport so edge targets never expose blank space.
  const offset = (center: number) =>
    strength * Math.max(100 * (1 - cue.zoom), Math.min(0, 50 - center * cue.zoom));
  return {strength, scale, x, y, w, h, dx: offset(x + w / 2), dy: offset(y + h / 2)};
}
