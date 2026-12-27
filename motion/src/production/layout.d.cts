export type Rect = {x:number;y:number;w:number;h:number};
export type Element = Rect & {id:string;scale?:number;rotation?:number;visible?:boolean};
export type Exception = {ids:[string,string];reason:string};
export type LayoutIssue = {kind:'safe-area'|'overlap';ids:string[];bounds?:Rect};
export function transformedBounds(rect:Element|Rect):Rect;
export function auditLayout(elements:Element[],safe:Rect,allowed?:Exception[]):LayoutIssue[];
export function validateCues(cues:{at:number;end:number;text:string}[],frames:number):void;
