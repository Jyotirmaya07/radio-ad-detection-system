import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowRightLeft,
  CheckCircle2,
  Clock3,
  Cpu,
  Database,
  Gauge,
  Play,
  Radio,
  RadioTower,
  RefreshCw,
  Server,
  ShieldCheck,
  Square,
  Waves,
  XCircle,
} from 'lucide-react';

const API_BASE =
  import.meta.env.VITE_API_BASE ||
  'http://127.0.0.1:8000/api/classifier';

const DEFAULT_STATIONS = [
  {
    station_id: 'Station_A',
    role: 'Primary',
    name: 'Live Primary Stream',
    frequency: 'Network A',
    stream_url:
      'https://ice5.somafm.com/groovesalad-128-mp3',
  },
  {
    station_id: 'Station_B',
    role: 'Alternate 1',
    name: 'Live Alternate Stream 1',
    frequency: 'Network B',
    stream_url:
      'https://ice5.somafm.com/dronezone-128-mp3',
  },
  {
    station_id: 'Station_C',
    role: 'Alternate 2',
    name: 'Live Alternate Stream 2',
    frequency: 'Network C',
    stream_url:
      'https://ice5.somafm.com/secretagent-128-mp3',
  },
];

const STATE_LABELS = {
  MONITORING_PRIMARY: 'Monitoring Primary',
  CONFIRMING_INTERRUPTION: 'Confirming Interruption',
  SCANNING_CANDIDATES: 'Evaluating Alternates',
  SWITCHED_TO_ALTERNATE: 'Switched to Alternate',
  LISTENING_ALTERNATE: 'Monitoring Alternate',
  PRIMARY_RECOVERY_CONFIRMING: 'Confirming Primary Recovery',
  PRIMARY_RECOVERY_CONFIRMED: 'Primary Recovery Confirmed',
  RETURNED_TO_PRIMARY: 'Returned to Primary',
  RESCANNING_ALTERNATES: 'Rescanning Alternates',
};

function formatUptime(seconds = 0) {
  const total = Math.max(0, Math.floor(seconds));
  const mins = Math.floor(total / 60);
  const secs = total % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(
    2,
    '0'
  )}`;
}

function classificationStyle(label) {
  if (label === 'Music') {
    return {
      text: 'text-emerald-300',
      badge:
        'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
    };
  }

  if (label === 'Advertisement') {
    return {
      text: 'text-rose-300',
      badge:
        'border-rose-500/30 bg-rose-500/10 text-rose-300',
    };
  }

  if (label === 'Jingle') {
    return {
      text: 'text-amber-300',
      badge:
        'border-amber-500/30 bg-amber-500/10 text-amber-300',
    };
  }

  return {
    text: 'text-slate-300',
    badge:
      'border-slate-700 bg-slate-800/60 text-slate-300',
  };
}

function MetricCard({
  icon: Icon,
  label,
  value,
  detail,
  accent = 'text-slate-100',
}) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-medium uppercase tracking-[0.14em] text-slate-500">
          {label}
        </span>
        <Icon className="h-4 w-4 text-slate-500" />
      </div>

      <div className={`mt-3 text-xl font-semibold ${accent}`}>
        {value}
      </div>

      <div className="mt-1 text-xs text-slate-500">
        {detail}
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const [stations, setStations] = useState(DEFAULT_STATIONS);

  const [status, setStatus] = useState(null);
  const [modelInfo, setModelInfo] = useState(null);

  const [loadingAction, setLoadingAction] = useState(false);
  const [loadingStatus, setLoadingStatus] = useState(false);

  const [error, setError] = useState('');

  const [validationLoading, setValidationLoading] =
    useState(false);

  const [validationResult, setValidationResult] =
    useState(null);

  const running = Boolean(status?.running);

  const lastDecision = status?.last_decision || null;

  const candidates =
    lastDecision?.candidate_evaluations || [];

  const recentDecisions =
    status?.recent_decisions || [];

  const activeStationId =
    status?.tuner_state?.active_station_id ||
    status?.active_station ||
    'Station_A';

  const activeStationName =
    status?.tuner_state?.station_name ||
    stations.find(
      (station) =>
        station.station_id === activeStationId
    )?.name ||
    activeStationId;

  const activeFrequency =
    status?.tuner_state?.frequency || '—';

  const refreshStatus = useCallback(
    async (quiet = false) => {
      try {
        if (!quiet) {
          setLoadingStatus(true);
        }

        const response = await fetch(
          `${API_BASE}/live-radio/status`
        );

        if (!response.ok) {
          throw new Error(
            `Status request failed (${response.status})`
          );
        }

        const data = await response.json();

        setStatus(data);

        if (data?.error) {
          setError(data.error);
        } else {
          setError('');
        }
      } catch (err) {
        setError(
          err?.message ||
            'Unable to connect to backend.'
        );
      } finally {
        if (!quiet) {
          setLoadingStatus(false);
        }
      }
    },
    []
  );

  useEffect(() => {
    refreshStatus();

    const interval = setInterval(() => {
      refreshStatus(true);
    }, 1000);

    return () => clearInterval(interval);
  }, [refreshStatus]);

  useEffect(() => {
    const loadModelInfo = async () => {
      try {
        const response = await fetch(
          `${API_BASE}/model-info`
        );

        if (!response.ok) return;

        const data = await response.json();

        setModelInfo(data);
      } catch {
        // Dashboard continues even if metadata is unavailable.
      }
    };

    loadModelInfo();
  }, []);

  const updateStation = (
    index,
    field,
    value
  ) => {
    setStations((previous) =>
      previous.map((station, currentIndex) =>
        currentIndex === index
          ? {
              ...station,
              [field]: value,
            }
          : station
      )
    );
  };

  const startLiveRadio = async () => {
    setLoadingAction(true);
    setError('');

    try {
      const payload = {
        stations: stations.map(
          ({
            station_id,
            name,
            frequency,
            stream_url,
          }) => ({
            station_id,
            name,
            frequency,
            stream_url,
          })
        ),
      };

      const response = await fetch(
        `${API_BASE}/live-radio/start`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(payload),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data?.detail ||
            `Unable to start live engine (${response.status})`
        );
      }

      setStatus(data);
    } catch (err) {
      setError(
        err?.message ||
          'Unable to start live radio engine.'
      );
    } finally {
      setLoadingAction(false);
    }
  };

  const stopLiveRadio = async () => {
    setLoadingAction(true);

    try {
      const response = await fetch(
        `${API_BASE}/live-radio/stop`,
        {
          method: 'POST',
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data?.detail ||
            `Unable to stop live engine (${response.status})`
        );
      }

      setStatus(data);
    } catch (err) {
      setError(
        err?.message ||
          'Unable to stop live radio engine.'
      );
    } finally {
      setLoadingAction(false);
    }
  };

  const runControlledDemo = async () => {
    setValidationLoading(true);
    setValidationResult(null);
    setError('');

    try {
      const response = await fetch(
        `${API_BASE}/final-live-demo`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data?.detail ||
            'Controlled validation failed.'
        );
      }

      setValidationResult(data);
    } catch (err) {
      setError(
        err?.message ||
          'Unable to execute controlled demo.'
      );
    } finally {
      setValidationLoading(false);
    }
  };

  const currentClass =
    lastDecision?.primary_detected_class ||
    'Waiting';

  const currentConfidence =
    lastDecision?.primary_confidence;

  const classStyle =
    classificationStyle(currentClass);

  const stateLabel =
    STATE_LABELS[
      lastDecision?.automation_state
    ] ||
    lastDecision?.automation_state ||
    (running ? 'Initializing' : 'Engine Stopped');

  const eventEvidence =
    lastDecision?.event_confirmation;

  const recoveryEvidence =
    lastDecision?.primary_recovery;

  const reversedEvents = useMemo(
    () =>
      [...recentDecisions]
        .reverse()
        .slice(0, 12),
    [recentDecisions]
  );

  const validationSummary =
    validationResult?.summary ||
    validationResult?.result ||
    {};

  const validationTuner =
    validationResult?.tuner_state || {};

  const validationSwitches =
    validationResult?.switch_events || [];

  return (
  <div className="ri-shell space-y-6 pb-14">

    {/* =====================================================
        HERO / AUTOMOTIVE CONTROL CONSOLE
       ===================================================== */}
    <section className="ri-hero rounded-[28px]">
      <div className="ri-grid-bg" />

      <div className="grid grid-cols-1 gap-6 px-6 py-6 lg:grid-cols-[1.2fr_0.8fr] lg:px-8 lg:py-7">

        {/* Left */}
        <div className="flex flex-col justify-between">
          <div>
            <div className="flex flex-wrap items-center gap-3">
              <span className="ri-pill rounded-full px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.18em] text-cyan-300">
                Autonomous Radio Intelligence
              </span>

              <span
                className={`flex items-center gap-2 rounded-full px-3 py-1 text-[10px] font-semibold ${
                  running
                    ? 'bg-emerald-500/10 text-emerald-300'
                    : 'bg-slate-800/70 text-slate-400'
                }`}
              >
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    running
                      ? 'animate-pulse bg-emerald-400'
                      : 'bg-slate-600'
                  }`}
                />
                {running ? 'LIVE' : 'STANDBY'}
              </span>
            </div>

            <h1 className="mt-4 max-w-3xl text-[2.35rem] font-semibold leading-[1.03] tracking-[-0.045em] text-white sm:text-[3.15rem]">
              Radio Intelligence
              <span className="block bg-gradient-to-r from-[#f0e7df] via-[#c69aaa] to-[#9cadbd] bg-clip-text text-transparent">
                Control Center
              </span>
            </h1>

            <p className="mt-4 max-w-xl text-[13px] leading-6 text-slate-400">
              Live audio is continuously analyzed,
              temporally verified and routed through an
              autonomous station-selection controller.
            </p>
          </div>

          <div className="mt-7 flex flex-wrap gap-2">
            <span className="ri-pill flex items-center gap-2 rounded-lg px-3 py-2 text-[11px] text-slate-400">
              <Waves className="h-3.5 w-3.5 text-cyan-400" />
              16 kHz audio
            </span>

            <span className="ri-pill flex items-center gap-2 rounded-lg px-3 py-2 text-[11px] text-slate-400">
              <Cpu className="h-3.5 w-3.5 text-indigo-400" />
              300-tree Random Forest
            </span>

            <span className="ri-pill flex items-center gap-2 rounded-lg px-3 py-2 text-[11px] text-slate-400">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
              2-of-3 confirmation
            </span>

            <span className="ri-pill flex items-center gap-2 rounded-lg px-3 py-2 text-[11px] text-slate-400">
              <ArrowRightLeft className="h-3.5 w-3.5 text-sky-400" />
              Autonomous switching
            </span>
          </div>

          <div className="mt-7 flex flex-wrap items-center gap-3">
            {!running ? (
              <button
                onClick={startLiveRadio}
                disabled={loadingAction}
                className="flex items-center gap-2 rounded-xl border border-white/10 bg-[#f3efe9] px-5 py-3 text-xs font-semibold text-[#17181d] shadow-[0_8px_24px_rgba(0,0,0,0.18)] transition-all duration-200 hover:-translate-y-0.5 hover:bg-white disabled:opacity-50"
              >
                <Play className="h-4 w-4" />
                Start Live Engine
              </button>
            ) : (
              <button
                onClick={stopLiveRadio}
                disabled={loadingAction}
                className="flex items-center gap-2 rounded-xl border border-[#c86f74]/25 bg-[#c86f74]/10 px-5 py-3 text-xs font-semibold text-[#d98b90] transition-all duration-200 hover:bg-[#c86f74]/15 disabled:opacity-50"
              >
                <Square className="h-4 w-4" />
                Stop Engine
              </button>
            )}

            <button
              onClick={() => refreshStatus(false)}
              className="flex items-center gap-2 rounded-xl border border-white/[0.07] bg-white/[0.035] px-4 py-3 text-xs font-medium text-slate-300 transition-all duration-200 hover:border-[#899caf]/25 hover:bg-white/[0.055]"
            >
              <RefreshCw
                className={`h-4 w-4 ${
                  loadingStatus ? 'animate-spin' : ''
                }`}
              />
              Refresh
            </button>
          </div>
        </div>

        {/* Premium automotive tuner */}
<div className="ri-dial-stage flex items-center justify-center">
  <div className="ri-tuner-wrap">

    <div className="ri-tuner-glow" />

    <div className="ri-dial">

      {/* Frequency scale */}
      <div className="ri-frequency-ring">
        {Array.from({ length: 24 }).map((_, index) => (
          <span
            key={`tick-${index}`}
            className={`ri-tick ${
              index % 3 === 0
                ? 'ri-tick-major'
                : ''
            }`}
            style={{
              transform: `rotate(${index * 15}deg)`,
            }}
          />
        ))}
      </div>


      {/* FM frequency references */}
      <span className="ri-frequency-label ri-frequency-label-1">
        88
      </span>

      <span className="ri-frequency-label ri-frequency-label-2">
        94
      </span>

      <span className="ri-frequency-label ri-frequency-label-3">
        100
      </span>

      <span className="ri-frequency-label ri-frequency-label-4">
        108
      </span>


      {/* Animated waveform ring */}
      <div className="ri-wave-ring">
        {Array.from({ length: 24 }).map((_, index) => (
          <span
            key={`wave-${index}`}
            className={`ri-wave-bar ${
              running ? 'ri-wave-live' : ''
            }`}
            style={{
              transform: `rotate(${index * 15}deg)`,
              animationDelay: `${index * 45}ms`,
            }}
          />
        ))}
      </div>


      {/* Orbit */}
      <div
        className={`ri-signal-orbit ${
          running
            ? 'ri-signal-orbit-live'
            : ''
        }`}
      />


      {/* Existing sweep */}
      {running && (
        <div className="ri-dial-sweep" />
      )}


      {/* Main display */}
      <div className="ri-tuner-center">

        <Radio className="relative z-10 mb-2 h-5 w-5 text-cyan-300" />

        <div className="relative z-10 text-[8px] font-semibold uppercase tracking-[0.22em] text-slate-600">
          Active Channel
        </div>

        <div className="relative z-10 mt-2 max-w-[125px] truncate text-[13px] font-semibold text-white">
          {activeStationName}
        </div>

        <div className="relative z-10 mt-1 text-sm font-semibold text-cyan-300">
          {activeFrequency}
        </div>


        <div className="relative z-10 mt-4 h-px w-14 bg-gradient-to-r from-transparent via-slate-700 to-transparent" />


        <div className="relative z-10 mt-3 text-[8px] uppercase tracking-[0.18em] text-slate-600">
          Detection
        </div>

        <div
          className={`relative z-10 mt-1 text-xs font-semibold ${
            currentClass === 'Music'
              ? 'ri-class-music'
              : currentClass === 'Advertisement'
              ? 'ri-class-advertisement'
              : currentClass === 'Jingle'
              ? 'ri-class-jingle'
              : 'text-slate-400'
          }`}
        >
          {currentClass}
          {currentConfidence !== undefined && (
            <>
              {' '}
              ·{' '}
              {Number(
                currentConfidence
              ).toFixed(1)}
              %
            </>
          )}
        </div>


        <div className="relative z-10 mt-3 flex items-center gap-1.5">
          <span
            className={`h-1.5 w-1.5 rounded-full ${
              running
                ? 'animate-pulse bg-emerald-400'
                : 'bg-slate-600'
            }`}
          />

          <span className="text-[8px] font-medium uppercase tracking-[0.16em] text-slate-600">
            {running
              ? 'Signal Processing'
              : 'Standby'}
          </span>
         </div>
       </div>
      </div>
    </div>
  </div>
</div>
</section>


    {/* Scope */}
    <section className="rounded-xl border border-slate-800/90 bg-slate-900/50 px-4 py-3">
      <div className="flex items-start gap-3">
        <RadioTower className="mt-0.5 h-4 w-4 shrink-0 text-cyan-400" />
        <p className="text-xs leading-5 text-slate-500">
          Current live input uses network radio streams
          decoded through FFmpeg. Classification and
          switching decisions operate continuously;
          physical RF/FM tuning will use the same tuner
          interface through a future automotive or SDR
          hardware adapter.
        </p>
      </div>
    </section>


    {error && (
      <section className="rounded-xl border border-rose-500/30 bg-rose-950/20 p-4">
        <div className="flex gap-3">
          <AlertTriangle className="h-4 w-4 text-rose-300" />
          <div className="text-xs text-rose-300">
            {error}
          </div>
        </div>
      </section>
    )}


    {/* =====================================================
    PREMIUM INTELLIGENCE SUMMARY
   ===================================================== */}
<section className="grid grid-cols-1 gap-4 xl:grid-cols-[1.4fr_0.6fr]">

  {/* Main active output */}
  <div className="ri-glass relative overflow-hidden rounded-3xl p-6">
    <div
      className="absolute -right-24 -top-24 h-64 w-64 rounded-full blur-3xl"
      style={{
        background:
          'radial-gradient(circle, rgba(114,47,71,0.16), transparent 68%)',
      }}
    />

    <div className="relative z-10">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[#899caf]">
            Active output
          </div>

          <div className="mt-3 text-3xl font-semibold tracking-[-0.04em] text-[#f3efe9]">
            {activeStationName}
          </div>

          <div className="mt-1 text-sm text-slate-500">
            {activeFrequency}
          </div>
        </div>

        <div
          className="rounded-2xl border px-4 py-3 text-right"
          style={{
            borderColor: 'rgba(154,86,109,0.22)',
            background: 'rgba(114,47,71,0.08)',
          }}
        >
          <div className="text-[9px] uppercase tracking-[0.18em] text-slate-500">
            Classification
          </div>

          <div
            className={`mt-1 text-xl font-semibold ${
              currentClass === 'Music'
                ? 'ri-class-music'
                : currentClass === 'Advertisement'
                ? 'ri-class-advertisement'
                : currentClass === 'Jingle'
                ? 'ri-class-jingle'
                : 'text-slate-300'
            }`}
          >
            {currentClass}
          </div>

          <div className="mt-1 text-xs text-slate-400">
            {currentConfidence !== undefined
              ? `${Number(currentConfidence).toFixed(1)}% confidence`
              : 'Waiting for inference'}
          </div>
        </div>
      </div>

      <div className="mt-7 grid grid-cols-2 gap-3 md:grid-cols-4">
        <div className="rounded-2xl bg-black/20 p-4">
          <div className="text-[9px] uppercase tracking-[0.14em] text-slate-600">
            Decision frames
          </div>
          <div className="mt-2 text-xl font-semibold text-[#f3efe9]">
            {status?.total_decisions ?? 0}
          </div>
        </div>

        <div className="rounded-2xl bg-black/20 p-4">
          <div className="text-[9px] uppercase tracking-[0.14em] text-slate-600">
            Runtime
          </div>
          <div className="mt-2 text-xl font-semibold text-[#f3efe9]">
            {formatUptime(status?.uptime_seconds || 0)}
          </div>
        </div>

        <div className="rounded-2xl bg-black/20 p-4">
          <div className="text-[9px] uppercase tracking-[0.14em] text-slate-600">
            Evidence
          </div>
          <div className="mt-2 text-xl font-semibold text-[#f3efe9]">
            {eventEvidence
              ? `${eventEvidence.votes}/${eventEvidence.required_votes}`
              : '0/2'}
          </div>
        </div>

        <div className="rounded-2xl bg-black/20 p-4">
          <div className="text-[9px] uppercase tracking-[0.14em] text-slate-600">
            Model
          </div>
          <div className="mt-2 text-xl font-semibold text-[#f3efe9]">
            RF
          </div>
          <div className="mt-0.5 text-[10px] text-slate-600">
            {modelInfo?.n_estimators ?? 300} trees
          </div>
        </div>
      </div>
    </div>
  </div>


  {/* Automation status */}
  <div className="ri-glass rounded-3xl p-6">
    <div className="flex items-center justify-between">
      <div className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[#899caf]">
        Automation
      </div>

      <ShieldCheck className="h-4 w-4 text-[#9a566d]" />
    </div>

    <div className="mt-5 text-2xl font-semibold tracking-[-0.03em] text-[#f3efe9]">
      {stateLabel}
    </div>

    <p className="mt-2 text-xs leading-5 text-slate-500">
      Temporal evidence and candidate scoring determine
      whether playback remains on the current station or
      switches automatically.
    </p>

    <div className="mt-6 grid grid-cols-2 gap-3">
      <div className="rounded-2xl border border-white/[0.05] bg-black/20 p-4">
        <div className="text-[9px] uppercase tracking-[0.14em] text-slate-600">
          Switches
        </div>

        <div className="mt-2 text-2xl font-semibold text-[#9a566d]">
          {status?.total_switches ?? 0}
        </div>
      </div>

      <div className="rounded-2xl border border-white/[0.05] bg-black/20 p-4">
        <div className="text-[9px] uppercase tracking-[0.14em] text-slate-600">
          Commands
        </div>

        <div className="mt-2 text-2xl font-semibold text-[#899caf]">
          {status?.tuner_state?.total_hardware_commands ?? 0}
        </div>
      </div>
    </div>

    <div className="mt-5 rounded-2xl border border-white/[0.05] bg-black/20 p-4">
      <div className="text-[9px] uppercase tracking-[0.14em] text-slate-600">
        Current decision
      </div>

      <div className="mt-2 text-xs leading-5 text-slate-300">
        {lastDecision?.reason ||
          'Waiting for live decision data.'}
      </div>
    </div>
  </div>
</section>
    


    {/* =====================================================
    ENGINE INSIGHT STRIP
   ===================================================== */}
<section className="ri-glass rounded-3xl p-5">

  <div className="grid grid-cols-1 gap-4 lg:grid-cols-[1.3fr_0.7fr]">

    <div>
      <div className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[#899caf]">
        Decision Intelligence
      </div>

      <div className="mt-3 text-lg font-semibold text-[#f3efe9]">
        {lastDecision?.reason ||
          'Waiting for live decision data.'}
      </div>

      <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="rounded-2xl border border-white/[0.05] bg-black/20 p-4">
          <div className="text-[9px] uppercase tracking-[0.14em] text-slate-600">
            Interruption
          </div>

          <div className="mt-2 text-xl font-semibold text-[#9a566d]">
            {eventEvidence
              ? `${eventEvidence.votes}/${eventEvidence.required_votes}`
              : '0/2'}
          </div>
        </div>

        <div className="rounded-2xl border border-white/[0.05] bg-black/20 p-4">
          <div className="text-[9px] uppercase tracking-[0.14em] text-slate-600">
            Primary Recovery
          </div>

          <div className="mt-2 text-xl font-semibold text-[#899caf]">
            {recoveryEvidence
              ? `${recoveryEvidence.votes}/2`
              : '0/2'}
          </div>
        </div>

        <div className="rounded-2xl border border-white/[0.05] bg-black/20 p-4">
          <div className="text-[9px] uppercase tracking-[0.14em] text-slate-600">
            Switch State
          </div>

          <div className="mt-2 text-sm font-semibold text-[#f3efe9]">
            {lastDecision?.switch_executed
              ? 'Executed'
              : 'No Switch'}
          </div>
        </div>
      </div>
    </div>


    <div className="rounded-2xl border border-white/[0.05] bg-black/20 p-5">

      <div className="flex items-center gap-2">
        <Cpu className="h-4 w-4 text-[#899caf]" />

        <div className="text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">
          Model Profile
        </div>
      </div>

      <div className="mt-4 space-y-3 text-xs">
        <div className="flex justify-between">
          <span className="text-slate-600">
            Classifier
          </span>

          <span className="text-slate-300">
            Random Forest
          </span>
        </div>

        <div className="flex justify-between">
          <span className="text-slate-600">
            Trees
          </span>

          <span className="text-slate-300">
            {modelInfo?.n_estimators ?? 300}
          </span>
        </div>

        <div className="flex justify-between">
          <span className="text-slate-600">
            Features
          </span>

          <span className="text-slate-300">
            {modelInfo?.feature_count ?? 22}
          </span>
        </div>

        <div className="flex justify-between">
          <span className="text-slate-600">
            Window
          </span>

          <span className="text-slate-300">
            {modelInfo?.window_duration ?? 2}s /
            {' '}
            {modelInfo?.window_step ?? 1}s
          </span>
        </div>

        <div className="flex justify-between">
          <span className="text-slate-600">
            Audio
          </span>

          <span className="text-slate-300">
            16 kHz mono
          </span>
        </div>
      </div>

    </div>

  </div>
</section>


    {/* =====================================================
    PREMIUM CHANNEL MATRIX
   ===================================================== */}
<section className="ri-glass overflow-hidden rounded-3xl">

  {/* Header */}
  <div className="flex flex-col gap-3 border-b border-white/[0.05] px-6 py-5 sm:flex-row sm:items-end sm:justify-between">
    <div>
      <div className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[#899caf]">
        Multi-station intelligence
      </div>

      <h2 className="mt-1 text-xl font-semibold tracking-[-0.02em] text-[#f3efe9]">
        Channel Matrix
      </h2>

      <p className="mt-1 text-xs text-slate-500">
        The active station is continuously monitored while
        alternate channels are scored in parallel.
      </p>
    </div>

    <div className="rounded-full border border-white/[0.06] bg-black/20 px-3 py-1.5 text-[9px] font-medium uppercase tracking-[0.14em] text-slate-500">
      Minimum alternate score · 65
    </div>
  </div>


  <div className="grid grid-cols-1 xl:grid-cols-[1.08fr_0.92fr]">

    {/* ==========================================
        ACTIVE CHANNEL
       ========================================== */}
    <div className="relative overflow-hidden border-b border-white/[0.05] p-6 xl:border-b-0 xl:border-r">

      <div
        className="pointer-events-none absolute -left-20 -top-20 h-72 w-72 rounded-full blur-3xl"
        style={{
          background:
            'radial-gradient(circle, rgba(114,47,71,0.17), transparent 68%)',
        }}
      />

      <div className="relative z-10">

        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-[#9a566d] shadow-[0_0_14px_rgba(154,86,109,0.55)]" />

              <span className="text-[9px] font-semibold uppercase tracking-[0.2em] text-[#9a566d]">
                Current output
              </span>
            </div>

            <div className="mt-4 text-3xl font-semibold tracking-[-0.04em] text-[#f3efe9]">
              {activeStationName}
            </div>

            <div className="mt-1 text-sm text-[#899caf]">
              {activeFrequency}
            </div>
          </div>

          <div className="rounded-xl border border-[#9a566d]/20 bg-[#722f47]/10 px-3 py-2 text-[9px] font-semibold uppercase tracking-[0.14em] text-[#c69aaa]">
            Active
          </div>
        </div>


        {/* Main active classification */}
        <div className="mt-8 rounded-3xl border border-white/[0.05] bg-black/20 p-5">

          <div className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">

            <div>
              <div className="text-[9px] uppercase tracking-[0.18em] text-slate-600">
                Live classification
              </div>

              <div
                className={`mt-2 text-3xl font-semibold tracking-[-0.03em] ${
                  currentClass === 'Music'
                    ? 'ri-class-music'
                    : currentClass === 'Advertisement'
                    ? 'ri-class-advertisement'
                    : currentClass === 'Jingle'
                    ? 'ri-class-jingle'
                    : 'text-slate-300'
                }`}
              >
                {currentClass}
              </div>
            </div>

            <div className="sm:text-right">
              <div className="text-[9px] uppercase tracking-[0.18em] text-slate-600">
                Confidence
              </div>

              <div className="mt-2 text-3xl font-semibold tracking-[-0.03em] text-[#f3efe9]">
                {currentConfidence !== undefined
                  ? `${Number(currentConfidence).toFixed(1)}%`
                  : '—'}
              </div>
            </div>

          </div>


          <div className="mt-5 ri-meter">
            <div
              style={{
                width: `${Math.min(
                  100,
                  Number(currentConfidence || 0)
                )}%`,
              }}
            />
          </div>


          <div className="mt-5 grid grid-cols-3 gap-3">

            <div className="rounded-2xl bg-white/[0.025] p-3">
              <div className="text-[8px] uppercase tracking-[0.13em] text-slate-600">
                Music votes
              </div>

              <div className="mt-1.5 text-sm font-semibold text-[#f3efe9]">
                {candidates.find(
                  (item) =>
                    item.station_id === activeStationId
                )?.music_votes ?? 0}
                /3
              </div>
            </div>


            <div className="rounded-2xl bg-white/[0.025] p-3">
              <div className="text-[8px] uppercase tracking-[0.13em] text-slate-600">
                Stability
              </div>

              <div className="mt-1.5 text-sm font-semibold text-[#f3efe9]">
                {candidates.find(
                  (item) =>
                    item.station_id === activeStationId
                )?.stability !== undefined
                  ? `${Math.round(
                      Number(
                        candidates.find(
                          (item) =>
                            item.station_id ===
                            activeStationId
                        )?.stability || 0
                      ) * 100
                    )}%`
                  : '—'}
              </div>
            </div>


            <div className="rounded-2xl bg-white/[0.025] p-3">
              <div className="text-[8px] uppercase tracking-[0.13em] text-slate-600">
                Score
              </div>

              <div className="mt-1.5 text-sm font-semibold text-[#f3efe9]">
                {candidates.find(
                  (item) =>
                    item.station_id === activeStationId
                )?.score !== undefined
                  ? Number(
                      candidates.find(
                        (item) =>
                          item.station_id ===
                          activeStationId
                      )?.score
                    ).toFixed(1)
                  : '—'}
              </div>
            </div>

          </div>
        </div>


        <div className="mt-5 text-[10px] leading-5 text-slate-600">
          Active playback changes only after interruption
          confirmation and successful alternate qualification.
        </div>

      </div>
    </div>


    {/* ==========================================
        ALTERNATE CHANNELS
       ========================================== */}
    <div className="p-6">

      <div className="mb-4 flex items-center justify-between">
        <div>
          <div className="text-[9px] font-semibold uppercase tracking-[0.18em] text-[#899caf]">
            Background scan
          </div>

          <div className="mt-1 text-sm font-medium text-[#f3efe9]">
            Candidate Channels
          </div>
        </div>

        <RadioTower className="h-4 w-4 text-[#899caf]" />
      </div>


      <div className="space-y-3">

        {stations
          .filter(
            (station) =>
              station.station_id !== activeStationId
          )
          .map((station) => {

            const live = candidates.find(
              (candidate) =>
                candidate.station_id ===
                station.station_id
            );

            const style =
              classificationStyle(
                live?.detected_class
              );

            return (
              <div
                key={station.station_id}
                className="group rounded-2xl border border-white/[0.055] bg-black/20 p-4 transition-all duration-200 hover:border-[#899caf]/20 hover:bg-white/[0.025]"
              >

                <div className="flex items-start justify-between gap-3">

                  <div>
                    <div className="text-[8px] font-medium uppercase tracking-[0.16em] text-slate-600">
                      {station.role}
                    </div>

                    <div className="mt-1 text-sm font-semibold text-[#f3efe9]">
                      {live?.station_name ||
                        station.name}
                    </div>

                    <div className="mt-0.5 text-[10px] text-slate-600">
                      {station.frequency}
                    </div>
                  </div>


                  <div className="text-right">
                    <div
                      className={`text-sm font-semibold ${style.text}`}
                    >
                      {live?.detected_class ||
                        'Waiting'}
                    </div>

                    <div className="mt-0.5 text-[10px] text-slate-500">
                      {live?.confidence !== undefined
                        ? `${Number(
                            live.confidence
                          ).toFixed(1)}%`
                        : '—'}
                    </div>
                  </div>

                </div>


                <div className="mt-4 ri-meter">
                  <div
                    style={{
                      width: `${Math.min(
                        100,
                        Number(
                          live?.confidence || 0
                        )
                      )}%`,
                    }}
                  />
                </div>


                <div className="mt-4 flex items-center justify-between gap-3">

                  <div className="flex gap-4">

                    <div>
                      <div className="text-[8px] uppercase text-slate-700">
                        Votes
                      </div>

                      <div className="mt-0.5 text-xs font-semibold text-slate-400">
                        {live?.music_votes ?? 0}/3
                      </div>
                    </div>


                    <div>
                      <div className="text-[8px] uppercase text-slate-700">
                        Stability
                      </div>

                      <div className="mt-0.5 text-xs font-semibold text-slate-400">
                        {live?.stability !== undefined
                          ? `${Math.round(
                              Number(
                                live.stability
                              ) * 100
                            )}%`
                          : '—'}
                      </div>
                    </div>


                    <div>
                      <div className="text-[8px] uppercase text-slate-700">
                        Score
                      </div>

                      <div className="mt-0.5 text-xs font-semibold text-slate-400">
                        {live?.score !== undefined
                          ? Number(
                              live.score
                            ).toFixed(1)
                          : '—'}
                      </div>
                    </div>

                  </div>


                  <span
                    className={`rounded-full border px-2.5 py-1 text-[8px] font-semibold uppercase tracking-[0.1em] ${
                      live?.is_qualified
                        ? 'border-[#8daa92]/20 bg-[#8daa92]/10 text-[#8daa92]'
                        : 'border-white/[0.05] bg-black/20 text-slate-600'
                    }`}
                  >
                    {live?.is_qualified
                      ? 'Qualified'
                      : 'Monitoring'}
                  </span>

                </div>

              </div>
            );
          })}

      </div>
    </div>

  </div>
</section>
     


    {/* =====================================================
    OPERATIONS CONSOLE
   ===================================================== */}
<section className="ri-glass overflow-hidden rounded-3xl">

  {/* Header */}
  <div className="flex flex-col gap-4 border-b border-white/[0.05] px-6 py-5 sm:flex-row sm:items-center sm:justify-between">

    <div>
      <div className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[#899caf]">
        Autonomous operations
      </div>

      <h2 className="mt-1 text-xl font-semibold tracking-[-0.02em] text-[#f3efe9]">
        Decision Console
      </h2>

      <p className="mt-1 text-xs text-slate-500">
        Live controller activity and reproducible switching validation.
      </p>
    </div>


    <button
      onClick={runControlledDemo}
      disabled={validationLoading}
      className="flex items-center justify-center gap-2 rounded-xl border border-[#9a566d]/20 bg-[#722f47]/10 px-4 py-2.5 text-[11px] font-semibold text-[#c69aaa] transition-all hover:bg-[#722f47]/15 disabled:opacity-50"
    >
      {validationLoading ? (
        <RefreshCw className="h-4 w-4 animate-spin" />
      ) : (
        <Play className="h-4 w-4" />
      )}

      {validationLoading
        ? 'Running validation'
        : 'Run Controlled Validation'}
    </button>

  </div>


  <div className="grid grid-cols-1 xl:grid-cols-[1.35fr_0.65fr]">

    {/* ==========================================
        LIVE DECISION FEED
       ========================================== */}
    <div className="border-b border-white/[0.05] p-6 xl:border-b-0 xl:border-r">

      <div className="mb-5 flex items-center justify-between">
        <div>
          <div className="text-[9px] font-semibold uppercase tracking-[0.18em] text-slate-600">
            Live activity
          </div>

          <div className="mt-1 text-sm font-medium text-[#f3efe9]">
            Controller Events
          </div>
        </div>

        <div className="flex items-center gap-2 rounded-full border border-white/[0.05] bg-black/20 px-3 py-1.5">
          <span
            className={`h-1.5 w-1.5 rounded-full ${
              running
                ? 'animate-pulse bg-[#8daa92]'
                : 'bg-slate-700'
            }`}
          />

          <span className="text-[9px] font-medium uppercase tracking-[0.14em] text-slate-600">
            {running ? 'Live feed' : 'Standby'}
          </span>
        </div>
      </div>


      <div className="max-h-[410px] space-y-1 overflow-y-auto pr-2">

        {reversedEvents.length === 0 ? (

          <div className="flex min-h-[250px] items-center justify-center">
            <div className="text-center">
              <Activity className="mx-auto h-5 w-5 text-slate-700" />

              <div className="mt-3 text-xs text-slate-600">
                Waiting for live decision frames.
              </div>
            </div>
          </div>

        ) : (

          reversedEvents.map((decision, index) => {

            const decisionStyle =
              classificationStyle(
                decision.primary_detected_class
              );

            return (
              <div
                key={`${decision.timestamp_sec}-${index}`}
                className="group grid grid-cols-[64px_18px_1fr] gap-3 py-3"
              >

                {/* Time */}
                <div className="pt-0.5 text-right font-mono text-[9px] text-slate-700">
                  {decision.timestamp}
                </div>


                {/* Timeline marker */}
                <div className="relative flex justify-center">

                  {index !== reversedEvents.length - 1 && (
                    <div className="absolute bottom-[-12px] top-4 w-px bg-white/[0.05]" />
                  )}

                  <div
                    className={`relative z-10 mt-1 h-2.5 w-2.5 rounded-full border ${
                      decision.switch_executed
                        ? 'border-[#9a566d] bg-[#9a566d] shadow-[0_0_12px_rgba(154,86,109,0.45)]'
                        : 'border-slate-700 bg-[#111216]'
                    }`}
                  />

                </div>


                {/* Event */}
                <div className="min-w-0 rounded-2xl border border-transparent px-3 py-2 transition group-hover:border-white/[0.05] group-hover:bg-white/[0.018]">

                  <div className="flex flex-wrap items-center gap-x-3 gap-y-1">

                    <span
                      className={`text-xs font-semibold ${decisionStyle.text}`}
                    >
                      {decision.primary_detected_class}
                    </span>

                    <span className="text-[10px] text-slate-600">
                      {Number(
                        decision.primary_confidence || 0
                      ).toFixed(1)}
                      %
                    </span>


                    {decision.switch_executed && (
                      <span className="rounded-full border border-[#9a566d]/20 bg-[#722f47]/10 px-2 py-0.5 text-[8px] font-semibold uppercase tracking-[0.12em] text-[#c69aaa]">
                        Switch executed
                      </span>
                    )}

                  </div>


                  <p className="mt-1.5 text-[11px] leading-5 text-slate-500">
                    {decision.reason}
                  </p>

                </div>

              </div>
            );
          })

        )}

      </div>

    </div>


    {/* ==========================================
        VALIDATION / SYSTEM HEALTH
       ========================================== */}
    <div className="p-6">

      <div>
        <div className="text-[9px] font-semibold uppercase tracking-[0.18em] text-[#899caf]">
          Validation status
        </div>

        <div className="mt-1 text-sm font-medium text-[#f3efe9]">
          System Confidence
        </div>
      </div>


      {/* 6/6 validation */}
      <div className="mt-5 rounded-3xl border border-[#8daa92]/15 bg-[#8daa92]/[0.045] p-5">

        <div className="flex items-start gap-3">

          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#8daa92]/10">
            <CheckCircle2 className="h-4 w-4 text-[#8daa92]" />
          </div>

          <div>
            <div className="text-2xl font-semibold tracking-[-0.03em] text-[#f3efe9]">
              6 / 6
            </div>

            <div className="mt-0.5 text-[10px] font-medium uppercase tracking-[0.14em] text-[#8daa92]">
              Controlled scenarios passed
            </div>
          </div>

        </div>


        <p className="mt-4 text-[11px] leading-5 text-slate-500">
          Regression validation covers advertisement and
          jingle switching, no-safe-alternate protection,
          false-switch prevention, automatic return and
          alternate failure rescan.
        </p>

      </div>


      {/* Validation result */}
      {validationResult ? (

        <div className="mt-4 rounded-2xl border border-white/[0.05] bg-black/20 p-4">

          <div className="flex items-center justify-between">
            <span className="text-[9px] uppercase tracking-[0.15em] text-slate-600">
              Latest validation
            </span>

            <span className="h-2 w-2 rounded-full bg-[#8daa92]" />
          </div>


          <div className="mt-4 space-y-3">

            <div className="flex items-center justify-between">
              <span className="text-[10px] text-slate-600">
                Final station
              </span>

              <span className="text-xs font-medium text-[#f3efe9]">
                {validationSummary.final_station ||
                  validationTuner.active_station_id ||
                  '—'}
              </span>
            </div>


            <div className="flex items-center justify-between">
              <span className="text-[10px] text-slate-600">
                Switches executed
              </span>

              <span className="text-xs font-medium text-[#f3efe9]">
                {validationSummary.total_switches ??
                  validationSwitches.length ??
                  0}
              </span>
            </div>


            <div className="flex items-center justify-between">
              <span className="text-[10px] text-slate-600">
                Status
              </span>

              <span className="text-xs font-medium text-[#8daa92]">
                Completed
              </span>
            </div>

          </div>

        </div>

      ) : (

        <div className="mt-4 rounded-2xl border border-white/[0.05] bg-black/20 p-4">

          <div className="flex items-start gap-3">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[#899caf]" />

            <div>
              <div className="text-xs font-medium text-slate-300">
                Validation ready
              </div>

              <p className="mt-1 text-[10px] leading-4 text-slate-600">
                Run the controlled demo to verify the
                classifier, temporal controller and tuner
                path end to end.
              </p>
            </div>
          </div>

        </div>

      )}


      {/* Current controller state */}
      <div className="mt-4 rounded-2xl border border-white/[0.05] bg-black/20 p-4">

        <div className="text-[9px] uppercase tracking-[0.15em] text-slate-600">
          Controller state
        </div>

        <div className="mt-2 text-sm font-semibold text-[#f3efe9]">
          {stateLabel}
        </div>

        <div className="mt-3 flex items-center justify-between text-[10px]">
          <span className="text-slate-600">
            Autonomous switches
          </span>

          <span className="font-medium text-[#9a566d]">
            {status?.total_switches ?? 0}
          </span>
        </div>

      </div>

    </div>

  </div>
</section>


    {/* =====================================================
    ADVANCED STREAM CONFIGURATION
   ===================================================== */}
<section className="ri-glass rounded-3xl">

  <details className="group">
    <summary className="flex cursor-pointer list-none items-center justify-between px-6 py-5">

      <div className="flex items-center gap-3">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-white/[0.05] bg-black/20">
          <Server className="h-4 w-4 text-[#899caf]" />
        </div>

        <div>
          <div className="text-[10px] font-semibold uppercase tracking-[0.18em] text-[#899caf]">
            Advanced configuration
          </div>

          <div className="mt-0.5 text-sm font-medium text-[#f3efe9]">
            Live Stream Sources
          </div>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <span className="hidden text-[10px] text-slate-600 sm:inline">
          {running
            ? 'Locked while engine is running'
            : '3 configured channels'}
        </span>

        <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-white/[0.05] bg-black/20 text-slate-500 transition-transform duration-200 group-open:rotate-180">
          ↓
        </div>
      </div>

    </summary>


    <div className="border-t border-white/[0.05] px-6 pb-6 pt-5">

      <p className="mb-5 max-w-3xl text-[11px] leading-5 text-slate-600">
        Direct audio stream URLs are decoded by FFmpeg and
        normalized to 16 kHz mono before entering the
        classifier pipeline.
      </p>


      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">

        {stations.map((station, index) => (

          <div
            key={station.station_id}
            className="rounded-2xl border border-white/[0.05] bg-black/20 p-4"
          >

            <div className="flex items-center justify-between">
              <div>
                <div className="text-[8px] font-semibold uppercase tracking-[0.16em] text-slate-600">
                  {station.role}
                </div>

                <div className="mt-1 text-xs font-medium text-[#f3efe9]">
                  {station.station_id}
                </div>
              </div>

              <span
                className={`h-2 w-2 rounded-full ${
                  activeStationId === station.station_id
                    ? 'bg-[#9a566d] shadow-[0_0_12px_rgba(154,86,109,0.45)]'
                    : 'bg-slate-700'
                }`}
              />
            </div>


            <label className="mt-4 block">
              <span className="text-[8px] font-medium uppercase tracking-[0.14em] text-slate-700">
                Station name
              </span>

              <input
                value={station.name}
                disabled={running}
                onChange={(event) =>
                  updateStation(
                    index,
                    'name',
                    event.target.value
                  )
                }
                className="mt-1.5 w-full rounded-xl border border-white/[0.05] bg-[#0c0d10] px-3 py-2.5 text-xs text-slate-300 outline-none transition focus:border-[#899caf]/25 disabled:cursor-not-allowed disabled:opacity-40"
              />
            </label>


            <label className="mt-3 block">
              <span className="text-[8px] font-medium uppercase tracking-[0.14em] text-slate-700">
                Channel label
              </span>

              <input
                value={station.frequency}
                disabled={running}
                onChange={(event) =>
                  updateStation(
                    index,
                    'frequency',
                    event.target.value
                  )
                }
                className="mt-1.5 w-full rounded-xl border border-white/[0.05] bg-[#0c0d10] px-3 py-2.5 text-xs text-slate-300 outline-none transition focus:border-[#899caf]/25 disabled:cursor-not-allowed disabled:opacity-40"
              />
            </label>


            <label className="mt-3 block">
              <span className="text-[8px] font-medium uppercase tracking-[0.14em] text-slate-700">
                Direct stream URL
              </span>

              <input
                value={station.stream_url}
                disabled={running}
                onChange={(event) =>
                  updateStation(
                    index,
                    'stream_url',
                    event.target.value
                  )
                }
                className="mt-1.5 w-full rounded-xl border border-white/[0.05] bg-[#0c0d10] px-3 py-2.5 font-mono text-[10px] text-slate-500 outline-none transition focus:border-[#899caf]/25 disabled:cursor-not-allowed disabled:opacity-40"
              />
            </label>

          </div>

        ))}

      </div>

    </div>
  </details>
</section>


    <div className="ri-glass flex flex-col gap-4 rounded-2xl px-5 py-4 sm:flex-row sm:items-center sm:justify-between">

  <div className="flex items-center gap-3">
    <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-[#9a566d]/15 bg-[#722f47]/10">
      <Waves className="h-4 w-4 text-[#9a566d]" />
    </div>

    <div>
      <div className="text-[9px] font-semibold uppercase tracking-[0.16em] text-[#899caf]">
        Signal Pipeline
      </div>

      <div className="mt-1 text-[11px] text-slate-500">
        Audio → preprocessing → 22 features → Random Forest
      </div>
    </div>
  </div>


  <div className="hidden h-8 w-px bg-white/[0.05] sm:block" />


  <div className="flex items-center gap-3">
    <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-[#899caf]/15 bg-[#899caf]/10">
      <ArrowRightLeft className="h-4 w-4 text-[#899caf]" />
    </div>

    <div>
      <div className="text-[9px] font-semibold uppercase tracking-[0.16em] text-[#899caf]">
        Decision Pipeline
      </div>

      <div className="mt-1 text-[11px] text-slate-500">
        Temporal evidence → station scoring → tuner control
      </div>
    </div>
  </div>

</div>

  </div>
);
}