import React, { useState, useEffect, useCallback, useRef } from 'react';
import { 
  Upload, 
  Scissors, 
  Tag, 
  Table, 
  Download, 
  GitFork, 
  RefreshCw, 
  CheckCircle, 
  AlertCircle, 
  Trash2, 
  FileAudio,
  Database
} from 'lucide-react';

const API_BASE = 'http://localhost:8000/api/dataset';

export default function DatasetBuilderPage() {
  const [stats, setStats] = useState({
    total_uploads: 0,
    total_generated_clips: 0,
    total_labelled_clips: 0,
    total_unlabelled_clips: 0,
    count_per_class: {
      advertisement: 0,
      promotional_jingle: 0,
      music_song: 0
    },
    duration_per_class: {
      advertisement: 0,
      promotional_jingle: 0,
      music_song: 0
    }
  });

  const [file, setFile] = useState(null);
  const [stationName, setStationName] = useState('Radio Mirchi 98.3');
  const [sourceName, setSourceName] = useState('Radio Capture');
  const [isUploading, setIsUploading] = useState(false);
  const [lastUpload, setLastUpload] = useState(null);
  const [uploadMessage, setUploadMessage] = useState(null);

  const [clipDuration, setClipDuration] = useState(8);
  const [overlap, setOverlap] = useState(0);
  const [isSplitting, setIsSplitting] = useState(false);
  const [splitMessage, setSplitMessage] = useState(null);

  const [clips, setClips] = useState([]);
  const [currentClipIndex, setCurrentClipIndex] = useState(0);
  const [notes, setNotes] = useState('');
  const [tableFilter, setTableFilter] = useState('All');
  const [actionMessage, setActionMessage] = useState(null);
  const audioRef = useRef(null);

  const fetchStats = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/stats`);
      if (res.ok) {
        const data = await res.json();
        setStats(data);
      }
    } catch (err) {
      console.error("Failed to fetch dataset stats:", err);
    }
  }, []);

  const fetchClips = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/clips`);
      if (res.ok) {
        const data = await res.json();
        setClips(data.clips || []);
      }
    } catch (err) {
      console.error("Failed to fetch clips:", err);
    }
  }, []);

  useEffect(() => {
    fetchStats();
    fetchClips();
  }, [fetchStats, fetchClips]);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return;

    setIsUploading(true);
    setUploadMessage(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('station_name', stationName);
    formData.append('source_name', sourceName);

    try {
      const res = await fetch(`${API_BASE}/upload`, {
        method: 'POST',
        body: formData,
      });

      const data = await res.json();
      if (res.ok) {
        setLastUpload(data);
        setUploadMessage({ type: 'success', text: `Upload successful! Duration: ${data.duration_seconds}s (${data.sample_rate}Hz, ${data.channels}ch)` });
        fetchStats();
      } else {
        setUploadMessage({ type: 'error', text: data.detail || 'Upload failed.' });
      }
    } catch (err) {
      setUploadMessage({ type: 'error', text: 'Error uploading file: ' + err.message });
    } finally {
      setIsUploading(false);
    }
  };

  const handleSplit = async () => {
    if (!lastUpload) {
      setSplitMessage({ type: 'error', text: 'Please upload a WAV audio recording first.' });
      return;
    }

    setIsSplitting(true);
    setSplitMessage(null);

    try {
      const res = await fetch(`${API_BASE}/split`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          upload_id: lastUpload.upload_id,
          clip_duration_seconds: parseFloat(clipDuration),
          overlap_seconds: parseFloat(overlap),
          station_name: stationName,
          source_name: sourceName
        }),
      });

      const data = await res.json();
      if (res.ok) {
        setSplitMessage({ type: 'success', text: `Generated ${data.total_clips} clips (16kHz Mono 8s WAV clips).` });
        await fetchClips();
        await fetchStats();
      } else {
        setSplitMessage({ type: 'error', text: data.detail || 'Clip generation failed.' });
      }
    } catch (err) {
      setSplitMessage({ type: 'error', text: 'Error generating clips: ' + err.message });
    } finally {
      setIsSplitting(false);
    }
  };

  const handleLabelClip = async (label) => {
    if (clips.length === 0 || !clips[currentClipIndex]) return;
    const clip = clips[currentClipIndex];

    try {
      const res = await fetch(`${API_BASE}/clips/${clip.clip_id}/label`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          multiclass_label: label,
          station_name: stationName,
          source_name: sourceName,
          notes: notes
        })
      });

      if (res.ok) {
        setActionMessage({ type: 'success', text: `Saved human_verified label '${label}' for clip '${clip.clip_id}'.` });
        setNotes('');
        await fetchClips();
        await fetchStats();
        if (currentClipIndex < clips.length - 1) {
          setCurrentClipIndex((prev) => prev + 1);
        }
      } else {
        const errData = await res.json();
        setActionMessage({ type: 'error', text: errData.detail || 'Save label failed.' });
      }
    } catch (err) {
      setActionMessage({ type: 'error', text: 'Error saving label: ' + err.message });
    }
  };

  const handleDeleteClip = async () => {
    if (clips.length === 0 || !clips[currentClipIndex]) return;
    const clip = clips[currentClipIndex];

    if (!window.confirm(`Delete clip '${clip.clip_id}'?`)) return;

    try {
      const res = await fetch(`${API_BASE}/clips/${clip.clip_id}`, { method: 'DELETE' });
      if (res.ok) {
        setActionMessage({ type: 'success', text: `Clip '${clip.clip_id}' deleted.` });
        await fetchClips();
        await fetchStats();
        if (currentClipIndex >= clips.length - 1 && currentClipIndex > 0) {
          setCurrentClipIndex((prev) => prev - 1);
        }
      }
    } catch (err) {
      setActionMessage({ type: 'error', text: 'Failed to delete clip: ' + err.message });
    }
  };

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
      if (e.key === '1') handleLabelClip('advertisement');
      if (e.key === '2') handleLabelClip('promotional_jingle');
      if (e.key === '3') handleLabelClip('music_song');
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [clips, currentClipIndex, notes]);

  const handleExportCSV = () => {
    window.open(`${API_BASE}/metadata/export`, '_blank');
  };

  const handleAssignSplits = async () => {
    try {
      const res = await fetch(`${API_BASE}/assign-splits`, { method: 'POST' });
      const data = await res.json();
      if (res.ok) {
        setActionMessage({ type: 'success', text: data.message });
        await fetchClips();
      }
    } catch (err) {
      setActionMessage({ type: 'error', text: 'Failed to assign splits.' });
    }
  };

  const currentClip = clips[currentClipIndex];

  const filteredClips = clips.filter((c) => {
    if (tableFilter === 'All') return true;
    if (tableFilter === 'Unlabelled') return c.annotation_status !== 'labelled';
    return c.multiclass_label === tableFilter;
  });

  return (
    <div className="space-y-8 pb-12">
      
      {/* Header */}
      <div className="border-b border-slate-800 pb-4">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <Database className="w-5 h-5 text-cyan-400" /> Dataset Management & Human Review
        </h1>
        <p className="text-xs text-slate-400 mt-1">
          Review, clip, and annotate dataset audio samples strictly across the 3 target classes: Music / Song, Advertisement, and Jingle.
        </p>
      </div>

      {/* 1. DATASET STATISTICS */}
      <div className="bg-slate-900/80 rounded-xl p-5 border border-slate-800 space-y-3">
        <h2 className="text-xs font-semibold text-slate-300 uppercase tracking-wider font-mono">
          Dataset Statistics Summary (Strict 3 Classes)
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3 text-center">
          <div className="bg-slate-950 p-3 rounded border border-slate-800">
            <div className="text-slate-400 text-[11px]">Total Record Uploads</div>
            <div className="text-base font-bold text-white mt-0.5">{stats.total_uploads}</div>
          </div>
          <div className="bg-slate-950 p-3 rounded border border-slate-800">
            <div className="text-slate-400 text-[11px]">Generated Audio Clips</div>
            <div className="text-base font-bold text-cyan-400 mt-0.5">{stats.total_generated_clips}</div>
          </div>
          <div className="bg-slate-950 p-3 rounded border border-slate-800">
            <div className="text-slate-400 text-[11px]">Labelled Clips</div>
            <div className="text-base font-bold text-emerald-400 mt-0.5">{stats.total_labelled_clips}</div>
          </div>
          <div className="bg-slate-950 p-3 rounded border border-slate-800">
            <div className="text-slate-400 text-[11px]">Remaining Clips</div>
            <div className="text-base font-bold text-amber-400 mt-0.5">{stats.total_unlabelled_clips}</div>
          </div>
          <div className="bg-slate-950 p-3 rounded border border-slate-800">
            <div className="text-slate-400 text-[11px]">Advertisement</div>
            <div className="text-sm font-semibold text-rose-400 mt-0.5">{stats.count_per_class.advertisement || 0}</div>
          </div>
          <div className="bg-slate-950 p-3 rounded border border-slate-800">
            <div className="text-slate-400 text-[11px]">Promo Jingle</div>
            <div className="text-sm font-semibold text-amber-400 mt-0.5">{stats.count_per_class.promotional_jingle || 0}</div>
          </div>
          <div className="bg-slate-950 p-3 rounded border border-slate-800">
            <div className="text-slate-400 text-[11px]">Music Song</div>
            <div className="text-sm font-semibold text-blue-400 mt-0.5">{stats.count_per_class.music_song || 0}</div>
          </div>
        </div>
      </div>

      {/* 2 & 3. UPLOAD WAV RECORDING & GENERATE AUDIO CLIPS */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        
        {/* Upload WAV Recording */}
        <div className="bg-slate-900/80 rounded-xl p-5 border border-slate-800 space-y-4">
          <h2 className="text-xs font-semibold text-slate-300 uppercase tracking-wider font-mono flex items-center gap-2">
            <Upload className="w-4 h-4 text-cyan-400" /> Upload WAV Recording
          </h2>

          <form onSubmit={handleUpload} className="space-y-3">
            <div className="border border-dashed border-slate-700 hover:border-cyan-500/50 rounded-lg p-4 text-center cursor-pointer">
              <input 
                type="file" 
                accept=".wav,.mp3,.m4a,.ogg" 
                onChange={(e) => setFile(e.target.files[0])}
                className="hidden"
                id="audio-upload-input"
              />
              <label htmlFor="audio-upload-input" className="cursor-pointer block">
                <FileAudio className="w-7 h-7 text-slate-400 mx-auto mb-1" />
                <span className="text-xs font-medium text-slate-200">
                  {file ? file.name : "Select Radio Audio Recording"}
                </span>
                <p className="text-[11px] text-slate-500 mt-1">Accepted: WAV, MP3, M4A, OGG</p>
              </label>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-[11px] font-mono text-slate-400 block mb-1">Station Name</label>
                <input 
                  type="text"
                  value={stationName}
                  onChange={(e) => setStationName(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1 text-xs text-white"
                />
              </div>
              <div>
                <label className="text-[11px] font-mono text-slate-400 block mb-1">Source Name</label>
                <input 
                  type="text"
                  value={sourceName}
                  onChange={(e) => setSourceName(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1 text-xs text-white"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={!file || isUploading}
              className="w-full bg-cyan-600 hover:bg-cyan-500 disabled:bg-slate-800 disabled:text-slate-500 text-white font-medium text-xs py-2 rounded transition-colors"
            >
              {isUploading ? 'Uploading...' : 'Upload Recording'}
            </button>
          </form>

          {uploadMessage && (
            <div className={`p-2.5 rounded text-xs flex items-center gap-2 ${uploadMessage.type === 'success' ? 'bg-emerald-950/40 text-emerald-300 border border-emerald-500/30' : 'bg-rose-950/40 text-rose-300 border border-rose-500/30'}`}>
              {uploadMessage.type === 'success' ? <CheckCircle className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
              <span>{uploadMessage.text}</span>
            </div>
          )}
        </div>

        {/* Generate Audio Clips */}
        <div className="bg-slate-900/80 rounded-xl p-5 border border-slate-800 space-y-4 flex flex-col justify-between">
          <div>
            <h2 className="text-xs font-semibold text-slate-300 uppercase tracking-wider font-mono flex items-center gap-2">
              <Scissors className="w-4 h-4 text-cyan-400" /> Generate Audio Clips
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              Converts recording into Mono, 16 kHz, WAV, 8-second clips.
            </p>

            <div className="grid grid-cols-2 gap-3 mt-4">
              <div>
                <label className="text-[11px] font-mono text-slate-400 block mb-1">Clip Duration (seconds)</label>
                <input 
                  type="number"
                  value={clipDuration}
                  onChange={(e) => setClipDuration(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1 text-xs text-white"
                  min="3"
                  max="60"
                />
              </div>
              <div>
                <label className="text-[11px] font-mono text-slate-400 block mb-1">Overlap (seconds)</label>
                <input 
                  type="number"
                  value={overlap}
                  onChange={(e) => setOverlap(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1 text-xs text-white"
                  min="0"
                  max="10"
                />
              </div>
            </div>
          </div>

          <div className="space-y-3">
            <button
              onClick={handleSplit}
              disabled={!lastUpload || isSplitting}
              className="w-full bg-blue-600 hover:bg-blue-500 disabled:bg-slate-800 disabled:text-slate-500 text-white font-medium text-xs py-2 rounded transition-colors"
            >
              {isSplitting ? 'Converting & Clipping...' : 'Generate 8-Second 16kHz WAV Clips'}
            </button>

            {splitMessage && (
              <div className={`p-2.5 rounded text-xs flex items-center gap-2 ${splitMessage.type === 'success' ? 'bg-emerald-950/40 text-emerald-300 border border-emerald-500/30' : 'bg-rose-950/40 text-rose-300 border border-rose-500/30'}`}>
                {splitMessage.type === 'success' ? <CheckCircle className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
                <span>{splitMessage.text}</span>
              </div>
            )}
          </div>
        </div>

      </div>

      {/* 4. CLIP ANNOTATION WORKSPACE (Strict 3 Classes) */}
      <div className="bg-slate-900/80 rounded-xl p-5 border border-slate-800 space-y-4">
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <h2 className="text-xs font-semibold text-slate-300 uppercase tracking-wider font-mono flex items-center gap-2">
            <Tag className="w-4 h-4 text-cyan-400" /> Clip Annotation Workspace (Strict 3 Target Classes)
          </h2>
          <span className="text-[11px] font-mono text-slate-400">Shortcuts: 1 to 3</span>
        </div>

        {currentClip ? (
          <div className="bg-slate-950 rounded-xl p-5 border border-slate-800 space-y-4">
            
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
              <div>
                <span className="text-slate-400 font-mono">Clip ID:</span> <span className="text-cyan-400 font-bold font-mono">{currentClip.clip_id}</span>
                <span className="mx-2 text-slate-600">|</span>
                <span className="text-slate-400 font-mono">Recording:</span> <span className="text-slate-200">{currentClip.original_upload}</span>
                <span className="mx-2 text-slate-600">|</span>
                <span className="text-slate-400 font-mono">Station:</span> <span className="text-slate-200">{currentClip.station_name}</span>
              </div>
              <div className="font-mono text-slate-400">
                Time: <span className="text-white">{currentClip.start_time_seconds}s - {currentClip.end_time_seconds}s</span> (Duration: {currentClip.duration_seconds}s)
              </div>
            </div>

            {/* Audio Player */}
            <div className="p-3 bg-slate-900 rounded-lg border border-slate-800">
              <audio 
                ref={audioRef}
                controls 
                key={currentClip.clip_id}
                className="w-full h-9 filter invert contrast-200"
                src={`${API_BASE}/clips/${currentClip.clip_id}/audio`}
              />
            </div>

            {/* 3 Dataset Class Label Buttons */}
            <div className="space-y-2">
              <label className="text-[11px] font-mono text-slate-400 block">Select Class Label (Press 1-3):</label>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {[
                  { label: 'advertisement', name: '1. Advertisement', color: 'bg-rose-900/40 hover:bg-rose-800 border-rose-500/40 text-rose-300' },
                  { label: 'promotional_jingle', name: '2. Promotional Jingle', color: 'bg-amber-900/40 hover:bg-amber-800 border-amber-500/40 text-amber-300' },
                  { label: 'music_song', name: '3. Music Song', color: 'bg-blue-900/40 hover:bg-blue-800 border-blue-500/40 text-blue-300' },
                ].map((btn) => (
                  <button
                    key={btn.label}
                    onClick={() => handleLabelClip(btn.label)}
                    className={`py-2.5 px-3 rounded text-xs font-semibold border transition-all ${btn.color}`}
                  >
                    {btn.name}
                  </button>
                ))}
              </div>
            </div>

            {/* Actions */}
            <div className="flex flex-col sm:flex-row items-center gap-3">
              <input 
                type="text"
                placeholder="Human reviewer notes..."
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="flex-1 bg-slate-900 border border-slate-800 rounded px-3 py-1.5 text-xs text-white"
              />

              <div className="flex items-center gap-2 w-full sm:w-auto">
                <button
                  onClick={() => handleLabelClip(currentClip.multiclass_label !== 'unlabelled' ? currentClip.multiclass_label : 'advertisement')}
                  className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-medium"
                >
                  Save Label
                </button>
                <button
                  onClick={() => setCurrentClipIndex((prev) => Math.min(clips.length - 1, prev + 1))}
                  className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-xs font-medium"
                >
                  Next Clip
                </button>
                <button
                  onClick={handleDeleteClip}
                  className="p-1.5 bg-rose-950 hover:bg-rose-900 text-rose-300 border border-rose-800 rounded"
                  title="Delete Clip"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>

          </div>
        ) : (
          <div className="p-6 text-center text-xs text-slate-500 border border-dashed border-slate-800 rounded-lg">
            No audio clips available. Upload a recording to generate clips.
          </div>
        )}

        {actionMessage && (
          <div className={`p-2.5 rounded text-xs flex items-center gap-2 ${actionMessage.type === 'success' ? 'bg-emerald-950/40 text-emerald-300 border border-emerald-500/30' : 'bg-rose-950/40 text-rose-300 border border-rose-500/30'}`}>
            {actionMessage.type === 'success' ? <CheckCircle className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
            <span>{actionMessage.text}</span>
          </div>
        )}
      </div>

      {/* METADATA PREVIEW & EXPORT METADATA */}
      <div className="bg-slate-900/80 rounded-xl p-5 border border-slate-800 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-3">
          <h2 className="text-xs font-semibold text-slate-300 uppercase tracking-wider font-mono flex items-center gap-2">
            <Table className="w-4 h-4 text-cyan-400" /> Metadata Registry Preview
          </h2>

          <div className="flex items-center gap-2">
            <button
              onClick={handleExportCSV}
              className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200 rounded flex items-center gap-1.5 border border-slate-700"
            >
              <Download className="w-3.5 h-3.5" /> Export Metadata
            </button>
            <button
              onClick={handleAssignSplits}
              className="px-3 py-1.5 bg-purple-950 hover:bg-purple-900 text-xs font-medium text-purple-300 rounded flex items-center gap-1.5 border border-purple-800"
            >
              <GitFork className="w-3.5 h-3.5" /> Assign Train/Val/Test Splits
            </button>
            <button
              onClick={() => { fetchStats(); fetchClips(); }}
              className="p-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded border border-slate-700"
              title="Refresh"
            >
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Filter Pills */}
        <div className="flex flex-wrap gap-1.5 text-xs">
          {['All', 'Unlabelled', 'advertisement', 'promotional_jingle', 'music_song'].map((f) => (
            <button
              key={f}
              onClick={() => setTableFilter(f)}
              className={`px-2.5 py-1 rounded text-[11px] font-mono transition-colors ${tableFilter === f ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/40 font-bold' : 'bg-slate-950 text-slate-400 hover:text-white border border-slate-800'}`}
            >
              {f}
            </button>
          ))}
        </div>

        {/* Table */}
        <div className="overflow-x-auto border border-slate-800 rounded-lg">
          <table className="w-full text-left font-mono text-[11px] text-slate-300">
            <thead className="bg-slate-950 text-slate-400 border-b border-slate-800 uppercase text-[10px]">
              <tr>
                <th className="p-2.5">Clip ID</th>
                <th className="p-2.5">Station</th>
                <th className="p-2.5">Duration</th>
                <th className="p-2.5">Multiclass Label</th>
                <th className="p-2.5">Binary Label</th>
                <th className="p-2.5">Split</th>
                <th className="p-2.5">Annotator</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 bg-slate-950/40">
              {filteredClips.length > 0 ? (
                filteredClips.map((c) => (
                  <tr key={c.clip_id} className="hover:bg-slate-900">
                    <td className="p-2.5 text-cyan-400 font-bold">{c.clip_id}</td>
                    <td className="p-2.5">{c.station_name || 'N/A'}</td>
                    <td className="p-2.5">{c.duration_seconds}s</td>
                    <td className="p-2.5">
                      <span className={`px-2 py-0.5 rounded text-[10px] ${
                        c.multiclass_label === 'advertisement' ? 'bg-rose-950 text-rose-400 font-bold' :
                        c.multiclass_label === 'promotional_jingle' ? 'bg-amber-950 text-amber-400 font-bold' :
                        c.multiclass_label === 'music_song' ? 'bg-blue-950 text-blue-400 font-bold' : 'bg-slate-900 text-slate-500'
                      }`}>
                        {c.multiclass_label}
                      </span>
                    </td>
                    <td className="p-2.5">
                      <span className={`px-2 py-0.5 rounded text-[10px] ${c.binary_label === 'ad_content' ? 'text-amber-400 font-bold' : c.binary_label === 'non_ad_content' ? 'text-emerald-400' : 'text-slate-500'}`}>
                        {c.binary_label}
                      </span>
                    </td>
                    <td className="p-2.5 text-slate-400">{c.split}</td>
                    <td className="p-2.5">
                      <span className={c.annotator === 'human_verified' ? 'text-emerald-400 font-bold' : 'text-slate-400'}>
                        {c.annotator || 'student'}
                      </span>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7" className="p-4 text-center text-slate-500">
                    No records found matching filter.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

    </div>
  );
}
