export function spring(t:number, t0=0, stiffness=180, damping=16, mass=1){
  const dt = t - t0;
  if(dt <= 0) return 0;
  const omega0 = Math.sqrt(Math.max(stiffness, 1e-6) / mass);
  const zeta = damping / (2 * Math.sqrt(Math.max(stiffness, 1e-6) * mass));
  if(zeta < 1){
    const omegaD = omega0 * Math.sqrt(1 - zeta*zeta);
    const envelope = Math.exp(-zeta * omega0 * dt);
    return 1 - envelope * (Math.cos(omegaD * dt) + (zeta * omega0 / omegaD) * Math.sin(omegaD * dt));
  }
  if(Math.abs(zeta - 1) < 1e-6){
    return 1 - Math.exp(-omega0 * dt) * (1 + omega0 * dt);
  }
  const omegaD = omega0 * Math.sqrt(zeta*zeta - 1);
  const envelope = Math.exp(-zeta * omega0 * dt);
  return 1 - envelope * (Math.cosh(omegaD * dt) + (zeta * omega0 / omegaD) * Math.sinh(omegaD * dt));
}

export function spatialPan(t:number, beats:{t:number;x:number}[], width:number){
  if(!beats.length) return 0;
  if(t <= beats[0].t) return beats[0].x;
  if(t >= beats[beats.length-1].t) return beats[beats.length-1].x;
  for(let i=1;i<beats.length;i++){
    if(t <= beats[i].t){
      const span = Math.max(1e-6, beats[i].t - beats[i-1].t);
      const eased = spring((t - beats[i-1].t) / span, 0, 90, 18);
      return beats[i-1].x + (beats[i].x - beats[i-1].x) * eased;
    }
  }
  return beats[beats.length-1].x + width * 0;
}

export function microDrift(t:number, amplitude=6, hz=0.15){
  return amplitude * Math.sin(2 * Math.PI * hz * t);
}

export function impactShake(t:number, tImpact:number, amplitude=10){
  const dt = t - tImpact;
  if(dt < 0) return 0;
  return amplitude * (1 - spring(dt, 0, 220, 14)) * Math.sin(28 * dt);
}

export function centerFirstReflow(progress:number, soloX:number, pairedX:number){
  const eased = spring(Math.max(0, Math.min(1, progress)), 0, 160, 18);
  return soloX + (pairedX - soloX) * eased;
}
