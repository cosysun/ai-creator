export const PAPER = '#FAF8F4';
export const INK = '#1C1917';
export const ACCENT = '#D94E2A';
export const MUTED = '#6B6560';
export const LINE = '#E6E0D6';
export const SURFACE = '#FFFCF7';

export type Aspect = '16:9' | '3:4' | '9:16';
export type Format = 'workflow' | 'concept' | 'tool' | 'news' | 'short';
export type Expression = 'smile' | 'curious' | 'surprised' | 'calm' | 'presenting' | 'thinking' | 'laptop';

export const PRESETS: Record<Aspect, {width:number;height:number;stage:{x:number;y:number;w:number;h:number};subtitle:{x:number;y:number;w:number;h:number};bottom:number}> = {
  '16:9': {width:1920,height:1080,stage:{x:80,y:100,w:1760,h:720},subtitle:{x:200,y:860,w:1520,h:80},bottom:140},
  '3:4': {width:1080,height:1440,stage:{x:60,y:360,w:960,h:760},subtitle:{x:60,y:1205,w:960,h:72},bottom:140},
  '9:16': {width:1080,height:1920,stage:{x:48,y:220,w:984,h:1160},subtitle:{x:64,y:1430,w:952,h:80},bottom:410},
};

export const ACTION_SFX: Record<string,string> = {
  enter:'pop', highlight:'ding', transition:'whoosh', money:'kaching', error:'buzzer', reject:'buzzer', toggle:'switch', slam:'slam',
};

export function stripCaption(text:string){
  return text.trim().replace(/[，。,.、；;：:]+$/,'');
}
