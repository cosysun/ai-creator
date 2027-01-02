import {validEvidence} from './evidence';
import {PRESETS, type Aspect} from '../v019/tokens';
import type {Box, HybridPlan, HybridShot} from './types';
import {SHOT_KINDS, TRANSITIONS} from './types';

export function canvasOf(aspect: Aspect) {
  return PRESETS[aspect];
}

export function boxInside(inner: Box, outer: Box) {
  return inner.x >= outer.x
    && inner.y >= outer.y
    && inner.x + inner.w <= outer.x + outer.w
    && inner.y + inner.h <= outer.y + outer.h;
}

export function checkShot(shot: HybridShot, aspect: Aspect, index: number): string[] {
  const issues: string[] = [];
  const spec = canvasOf(aspect);
  if (!SHOT_KINDS.includes(shot.kind)) {
    issues.push(`第 ${index} 镜种类无效`);
    return issues;
  }
  if (!(shot.duration_ms > 0)) issues.push(`第 ${index} 镜缺少时长`);
  if (shot.kind === 'breath') {
    if (shot.duration_ms < 2000 || shot.duration_ms > 4000) {
      issues.push(`第 ${index} 镜呼吸镜须为 2–4 秒`);
    }
    if (shot.overlay_text) issues.push(`第 ${index} 镜呼吸镜不能加大字遮挡`);
  }
  if (shot.kind === 'stock-hud') {
    if (!shot.hud?.box) issues.push(`第 ${index} 镜 HUD 缺少安全区盒子`);
    else if (!boxInside(shot.hud.box, spec.stage)) issues.push(`第 ${index} 镜 HUD 超出舞台安全区`);
    if ((shot.hud?.opacity ?? 0.28) > 0.45) issues.push(`第 ${index} 镜毛玻璃过重，会盖住实拍`);
  }
  if (shot.kind === 'product-focus') {
    if (!shot.focus || shot.focus.crop.length !== 4) {
      issues.push(`第 ${index} 镜产品焦点需要 [左,上,宽,高] 万分比`);
    }
    if (!shot.source || !['playwright', 'vhs', 'local-capture'].includes(shot.source)) {
      issues.push(`第 ${index} 镜产品录屏须标明 playwright / vhs / local-capture`);
    }
  }
  if (shot.kind === 'data-causal' && !validEvidence(shot)) {
    issues.push(`第 ${index} 镜数据因果镜缺少有效数据、单位、连接或来源`);
  }
  if (shot.transition && !TRANSITIONS.includes(shot.transition)) {
    issues.push(`第 ${index} 镜转场无效`);
  }
  return issues;
}

export function checkPlan(plan: HybridPlan): string[] {
  const issues: string[] = [];
  if (!plan.library?.visual_query) issues.push('分镜前须记录 visual.py 检索词');
  if (!plan.library?.motion_prompt_ids?.length) issues.push('分镜前须记录采用的 Motion Prompt 编号');
  if (!plan.library?.creative_methods?.length) issues.push('分镜前须记录 creative-research 方法编号');
  if (!plan.library?.review_status) issues.push('须记录镜头库复盘状态');
  if ((plan.shots || []).length < 4) issues.push('混剪计划至少包含四类镜头中的可组合序列');
  const kinds = new Set(plan.shots.map((shot) => shot.kind));
  for (const kind of SHOT_KINDS) {
    if (!kinds.has(kind)) issues.push(`计划缺少镜头种类: ${kind}`);
  }
  let previous: string | undefined;
  plan.shots.forEach((shot, i) => {
    issues.push(...checkShot(shot, plan.aspect, i + 1));
    if (previous && shot.kind === previous && shot.kind !== 'breath') {
      issues.push(`第 ${i + 1} 镜与上一镜重复同一模板 ${shot.kind}`);
    }
    previous = shot.kind;
  });
  return issues;
}
