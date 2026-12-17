// Demovideoen som en React-side med framer-motion. Playwright tar den opp i
// sanntid (opptak.mjs), og ffmpeg legger på fortellerstemmen.
// Data kommer fra data.js: window.DATA = { scener, varighet, logg, maling }.
import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { motion, AnimatePresence } from 'framer-motion';

const D = window.DATA;
const PAUSE = D.pause ?? 0.7;
export const lengde = (s) => (D.varighet[s.id] ?? 4) + (s.ekstra ?? 0) + PAUSE;

const FARGER = {
  verksmesteren: '#f6dc94', sikkerhetsnissen: '#ff7a7f', lesbarhetsnissen: '#7cc4ff',
  testnissen: '#a5e37a', kontrollnissen: '#d39bff',
};

function Bilde({ s, dur }) {
  return (
    <div className="fyll">
      <motion.img src={s.bilde} className="bakgrunn" initial={{ scale: 1.0 }} animate={{ scale: 1.09 }}
        transition={{ duration: dur, ease: 'linear' }} />
      <div className="slor" />
      {s.team && (
        <motion.div className="team" initial={{ opacity: 0, scale: 0.8, rotate: -4 }} animate={{ opacity: 1, scale: 1, rotate: -3 }}
          transition={{ delay: 0.3, type: 'spring', stiffness: 140 }}>🎄 {s.team}</motion.div>
      )}
      <div className="tekstboks">
        {s.over && <motion.div className="over" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>{s.over}</motion.div>}
        <motion.h1 initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8 }}>{s.tittel}</motion.h1>
        {s.under && <motion.p className="under" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.6 }}>{s.under}</motion.p>}
        <ul className="punkter">
          {(s.punkter ?? []).map((p, i) => (
            <motion.li key={i} initial={{ opacity: 0, x: -30 }} animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 1.2 + i * ((dur - 3) / Math.max(1, (s.punkter.length))), duration: 0.5 }}>{p}</motion.li>
          ))}
        </ul>
      </div>
    </div>
  );
}

function farge(linje) {
  const m = Object.keys(FARGER).find((n) => linje.includes(n));
  return m ? FARGER[m] : '#cdbfa6';
}

function Logg({ s, dur }) {
  const linjer = D.logg[s.logg] ?? [];
  const [vis, setVis] = useState(0);
  const boks = useRef(null);
  useEffect(() => {
    const steg = (dur * 0.88 * 1000) / Math.max(1, linjer.length);
    const t = setInterval(() => setVis((v) => Math.min(linjer.length, v + 1)), steg);
    return () => clearInterval(t);
  }, []);
  useEffect(() => { if (boks.current) boks.current.scrollTop = boks.current.scrollHeight; }, [vis]);
  return (
    <div className="fyll terminal-scene">
      <div className="scenetittel">{s.tittel}<span className="chip">{s.chip}</span></div>
      <div className="terminal">
        <div className="terminal-topp"><i /><i /><i /><span>{s.kommando}</span></div>
        <div className="terminal-kropp" ref={boks}>
          {linjer.slice(0, vis).map((l, i) => (
            <motion.div key={i} className={'tl ' + (l.k ?? '')} style={{ color: l.k === 'dom' ? '#fff' : farge(l.t) }}
              initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.2 }}>{l.t || '\u00a0'}</motion.div>
          ))}
        </div>
      </div>
      {s.tekster && <Tekster tekster={s.tekster} dur={dur} />}
    </div>
  );
}

function Tekster({ tekster, dur }) {
  const [i, setI] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setI((x) => Math.min(tekster.length - 1, x + 1)), (dur * 1000) / tekster.length);
    return () => clearInterval(t);
  }, []);
  return (
    <AnimatePresence mode="wait">
      <motion.div key={i} className="teksting" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }}>
        {tekster[i]}
      </motion.div>
    </AnimatePresence>
  );
}

function Node({ x, y, ikon, navn, rolle, delay, glod }) {
  return (
    <motion.div className="node" style={{ left: x, top: y, borderColor: FARGER[navn] }}
      initial={{ opacity: 0, scale: 0.6 }} animate={{ opacity: 1, scale: 1, boxShadow: glod ? `0 0 40px ${FARGER[navn]}66` : 'none' }}
      transition={{ delay, type: 'spring', stiffness: 120 }}>
      <div className="ikon">{ikon}</div>
      <div className="navn" style={{ color: FARGER[navn] }}>{navn}</div>
      <div className="rolle">{rolle}</div>
    </motion.div>
  );
}

function Pil({ d, delay, farge: f, tekst, tx, ty }) {
  return (
    <>
      <motion.path d={d} stroke={f} strokeWidth="3" fill="none" strokeDasharray="8 6" markerEnd="url(#spiss)"
        initial={{ pathLength: 0, opacity: 0 }} animate={{ pathLength: 1, opacity: 1 }} transition={{ delay, duration: 1 }} />
      {tekst && <motion.text x={tx} y={ty} fill={f} fontSize="17" textAnchor="middle" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: delay + 0.6 }}>{tekst}</motion.text>}
    </>
  );
}

function Diagram({ s, dur }) {
  const t = (f) => f * dur;
  return (
    <div className="fyll diagram-scene">
      <div className="scenetittel">{s.tittel}</div>
      <svg className="pilflate" viewBox="0 0 1280 720">
        <defs><marker id="spiss" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#d8b15a" /></marker></defs>
        <Pil d="M560 230 C 400 280, 260 300, 230 380" delay={t(0.12)} farge="#ff7a7f" tekst="oppdrag" tx={330} ty={290} />
        <Pil d="M640 240 L 640 375" delay={t(0.12)} farge="#7cc4ff" tekst="oppdrag" tx={690} ty={320} />
        <Pil d="M720 230 C 880 280, 1020 300, 1050 380" delay={t(0.12)} farge="#a5e37a" tekst="oppdrag" tx={950} ty={290} />
        <Pil d="M760 160 C 980 130, 1120 140, 1150 170" delay={t(0.45)} farge="#d39bff" tekst="utkast →" tx={990} ty={125} />
        <Pil d="M1120 240 C 1000 250, 860 220, 770 200" delay={t(0.58)} farge="#d39bff" tekst="SEND TILBAKE" tx={960} ty={262} />
      </svg>
      <Node x={520} y={110} ikon="🎅" navn="verksmesteren" rolle="deler ut, avgjør, skriver dommen" delay={t(0.02)} glod />
      <Node x={120} y={390} ikon="🔐" navn="sikkerhetsnissen" rolle="§1 §2 §5 §9" delay={t(0.15)} />
      <Node x={520} y={390} ikon="🔍" navn="lesbarhetsnissen" rolle="§3 §4 §7 §8" delay={t(0.17)} />
      <Node x={920} y={390} ikon="🧪" navn="testnissen" rolle="§6, foreslår tester" delay={t(0.19)} />
      <Node x={1010} y={160} ikon="✅" navn="kontrollnissen" rolle="sier nei" delay={t(0.42)} />
      <motion.div className="samtidig" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: t(0.28) }}>⇉ tre nisser samtidig, hver i sin tråd</motion.div>
      <ul className="diagram-punkter">
        {(s.punkter ?? []).map((p, i) => (
          <motion.li key={i} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: t(0.66 + i * 0.1) }}>{p}</motion.li>
        ))}
      </ul>
    </div>
  );
}

const DOM = { slem: ['🔴', 'SLEM', '#e5484f'], snill: ['🟢', 'SNILL', '#3fb950'], sjekkes: ['🟡', 'SJEKKES TO GANGER', '#d8b15a'] };

function Dommer({ s, dur }) {
  return (
    <div className="fyll dommer-scene">
      <div className="scenetittel">{s.tittel}</div>
      <div className="kort-rad">
        {s.kort.map((k, i) => {
          const [e, navn, f] = DOM[k.dom] ?? ['⚪', k.dom, '#888'];
          return (
            <motion.div key={i} className="kort" style={{ borderColor: f }} initial={{ opacity: 0, y: 40, rotate: -2 }}
              animate={{ opacity: 1, y: 0, rotate: 0 }} transition={{ delay: 0.4 + i * (dur / 4), type: 'spring' }}>
              <div className="pr">PR #{k.pr}</div>
              <div className="prtittel">{k.tittel}</div>
              <div className="dom" style={{ background: f }}>{e} {navn}</div>
              <ul>{k.funn.map((f2, j) => <li key={j}>{f2}</li>)}</ul>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}

function Maling({ s, dur }) {
  const r = D.maling ?? [];
  return (
    <div className="fyll maling-scene">
      <div className="scenetittel">{s.tittel}</div>
      <table className="maletabell">
        <thead><tr><th>PR</th><th>Dom</th><th>Feller funnet</th><th>Bom</th><th>Brudd utenfor fasit</th></tr></thead>
        <tbody>
          {r.map((x, i) => (
            <motion.tr key={x.pr} initial={{ opacity: 0, x: -40 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.5 + i * 0.8 }}>
              <td>#{x.pr}</td><td>{x.dom} {x.riktig_dom ? '✅' : '❌'}</td>
              <td>{x.treff.length}/{x.treff.length + x.bom.length}</td>
              <td className="liten">{x.bom.join(', ') || '–'}</td><td>{x.falske.length}</td>
            </motion.tr>
          ))}
        </tbody>
      </table>
      <ul className="punkter maling-punkter">
        {(s.punkter ?? []).map((p, i) => (
          <motion.li key={i} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 3 + i * ((dur - 4) / s.punkter.length) }}>{p}</motion.li>
        ))}
      </ul>
    </div>
  );
}

const TYPER = { bilde: Bilde, logg: Logg, diagram: Diagram, dommer: Dommer, maling: Maling };

function App() {
  const [i, setI] = useState(-1);
  useEffect(() => {
    window.startVideo = () => {
      let t = 0;
      D.scener.forEach((s, n) => { setTimeout(() => setI(n), t * 1000); t += lengde(s); });
      setTimeout(() => setI(D.scener.length), t * 1000);
      return t;
    };
    window.totalLengde = D.scener.reduce((a, s) => a + lengde(s), 0);
    const n = new URLSearchParams(location.search).get('scene');
    if (n !== null) setI(Number(n));  // for stillbilder: åpne rett på én scene
  }, []);
  const s = D.scener[i];
  const Komp = s && TYPER[s.type];
  return (
    <div className="lerret">
      <AnimatePresence>
        {Komp && (
          <motion.div key={i} className="fyll" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.35 }}>
            <Komp s={s} dur={lengde(s)} />
          </motion.div>
        )}
      </AnimatePresence>
      {s && s.del && <div className="del">{s.del}</div>}
      {s && <div className="merke">🎄 Snill eller slem · javaBin julehackaton 2026</div>}
    </div>
  );
}

createRoot(document.getElementById('rot')).render(<App />);
