import type {HybridShot} from './types';

export function validEvidence({component, evidence: e}: HybridShot) {
  if (!e || !e.source?.trim()) return false;
  if (component === 'scale-bar-chart') {
    return Boolean(e.unit?.trim() && e.bars?.length && e.bars.every(
      b => b.label.trim() && Number.isFinite(b.value) && b.value >= 0));
  }
  const nodes = e.nodes ?? [];
  return component === 'node-topology' && nodes.length > 1 &&
    nodes.every(n => n.trim()) && new Set(nodes).size === nodes.length &&
    Boolean(e.edges?.length && e.edges.every(pair => pair.length === 2 &&
      pair[0] !== pair[1] && pair.every(n => nodes.includes(n))));
}
