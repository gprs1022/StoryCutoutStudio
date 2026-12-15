import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Player, PlayerRef } from '@remotion/player';
import { StoryScene } from '../StoryScene';
import { interpolateKeyframes, savePose, setBoneRotation, sliceScene } from '../timeline';
import {
  AmbientEffect,
  AspectRatio,
  DIMENSIONS,
  MouthShape,
  PoseMood,
  PoseState,
  ProductionMode,
  QualityPreset,
  SceneData,
  StoryProject,
  StylePresetId,
} from '../types';

type InspectorTab = 'scene' | 'character' | 'subtitles' | 'story';

interface VoiceCatalogEntry {
  id: string;
  label: string;
  lang: string;
  provider: string;
  category: string;
  installed: boolean;
  setupHint?: string | null;
  defaultPitch: number;
  defaultSpeed: number;
  roles?: string[];
  description?: string;
}

interface CastSuggestion {
  id: string;
  name: string;
  gender: string;
  ageGroup: string;
  role: string;
  recommendedVoice: string;
  options: Array<{ id: string; label: string; installed: boolean; setupHint?: string | null }>;
}

function formatTimecode(sec: number): string {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  const cs = Math.floor((sec % 1) * 100);
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}.${String(cs).padStart(2, '0')}`;
}

export const FrameEditor: React.FC = () => {
  const [project, setProject] = useState<StoryProject | null>(null);
  const [sceneIdx, setSceneIdx] = useState(0);
  const [frame, setFrame] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [isMuted, setIsMuted] = useState(false);
  const [selectedChar, setSelectedChar] = useState<string>('');
  const [selectedBone, setSelectedBone] = useState<string>('upper_arm_right');
  const [activeTab, setActiveTab] = useState<InspectorTab>('scene');
  const [timelineZoom, setTimelineZoom] = useState(1);
  const [exportQuality, setExportQuality] = useState<QualityPreset>('hd');
  const [renderEngine, setRenderEngine] = useState<'auto' | 'threejs' | 'fast_canvas' | 'remotion'>('auto');
  const [activeEngineLabel, setActiveEngineLabel] = useState<string>('');
  const [isExporting, setIsExporting] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [storyDraft, setStoryDraft] = useState('');
  const [voiceCatalog, setVoiceCatalog] = useState<VoiceCatalogEntry[]>([]);
  const [storyCast, setStoryCast] = useState<CastSuggestion[]>([]);
  const [storyVoices, setStoryVoices] = useState<Record<string, string>>({});
  const [isAuditioning, setIsAuditioning] = useState(false);
  const [auditionPlayer, setAuditionPlayer] = useState<{ voice: string; url: string } | null>(null);
  const [undoStack, setUndoStack] = useState<StoryProject[]>([]);
  const [redoStack, setRedoStack] = useState<StoryProject[]>([]);
  const [status, setStatus] = useState('Ready');
  const [isDraggingPlayhead, setIsDraggingPlayhead] = useState(false);

  const playerRef = useRef<PlayerRef>(null);
  const trackAreaRef = useRef<HTMLDivElement>(null);
  const keyHandlerRef = useRef<(e: KeyboardEvent) => void>(() => {});

  useEffect(() => {
    fetch('/api/project')
      .then(async (r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((data: StoryProject) => {
        setProject(data);
        setExportQuality(data.quality || 'hd');
        const firstChar = Object.keys(data.characters)[0] || '';
        setSelectedChar(firstChar);
      })
      .catch((err) => setStatus(`Error: ${err.message}`));

    fetch('/api/engine')
      .then((r) => (r.ok ? r.json() : null))
      .then((eng) => {
        if (eng && eng.ok) {
          setRenderEngine((eng.requestedEngine || 'auto') as 'auto' | 'threejs' | 'fast_canvas' | 'remotion');
          setActiveEngineLabel(eng.activeEngine || '');
        }
      })
      .catch(() => {});

    fetch('/api/voices')
      .then((r) => (r.ok ? r.json() : null))
      .then((res) => {
        if (res && res.ok && Array.isArray(res.voices)) {
          setVoiceCatalog(res.voices);
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!isPlaying) return;
    const id = window.setInterval(() => {
      const f = playerRef.current?.getCurrentFrame();
      if (typeof f === 'number') setFrame(f);
    }, 40);
    return () => window.clearInterval(id);
  }, [isPlaying]);

  const totalProjectDuration = useMemo(() => {
    if (!project) return 0;
    return project.scenes.reduce((acc, s) => acc + s.duration, 0);
  }, [project]);

  const scene = project?.scenes[sceneIdx];
  const fps = scene?.fps || project?.fps || 30;
  const totalFrames = scene ? Math.max(1, Math.round(scene.duration * fps)) : 1;

  const seekTo = (f: number) => {
    const clamped = Math.max(0, Math.min(totalFrames - 1, Math.round(f)));
    setFrame(clamped);
    playerRef.current?.seekTo(clamped);
  };

  const togglePlay = () => {
    if (!playerRef.current) return;
    if (isPlaying) {
      playerRef.current.pause();
      setIsPlaying(false);
    } else {
      playerRef.current.play();
      setIsPlaying(true);
    }
  };

  // Keyboard shortcuts: Space, ArrowLeft, ArrowRight, Home, End
  keyHandlerRef.current = (e: KeyboardEvent) => {
    const tag = (e.target as HTMLElement)?.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
    if (e.code === 'Space') {
      e.preventDefault();
      togglePlay();
    } else if (e.code === 'ArrowLeft') {
      e.preventDefault();
      seekTo(frame - (e.shiftKey ? 10 : 1));
    } else if (e.code === 'ArrowRight') {
      e.preventDefault();
      seekTo(frame + (e.shiftKey ? 10 : 1));
    } else if (e.code === 'Home') {
      e.preventDefault();
      seekTo(0);
    } else if (e.code === 'End') {
      e.preventDefault();
      seekTo(totalFrames - 1);
    }
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => keyHandlerRef.current(e);
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  if (!project || !scene) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100vh', background: '#090c12', color: '#94a3b8' }}>
        Loading StoryCutout Studio...
      </div>
    );
  }

  const dims = DIMENSIONS[project.aspect || '9:16'].hd;
  const currentTime = Number((frame / fps).toFixed(2));
  const playheadPct = totalFrames > 1 ? (frame / (totalFrames - 1)) * 100 : 0;

  const castIds =
    scene.cast && scene.cast.length > 0
      ? scene.cast
      : Array.from(new Set(scene.segments.map((s) => s.who))).filter((id) => Boolean(project.characters[id]));

  const activeChar = selectedChar && project.characters[selectedChar] ? selectedChar : castIds[0] || '';
  const activeCharConfig = project.characters[activeChar];
  const placement = scene.placements?.[activeChar] || { x: 0.5, y: 0.6, scale: 1.0, pose: 'idle' as PoseMood };
  const rigBones = activeCharConfig?.rigData?.bones || [];
  const activeBoneObj = rigBones.find((b) => b.id === selectedBone) || rigBones[0];
  const activeBoneId = activeBoneObj?.id || selectedBone;

  const commitProject = (updater: (prev: StoryProject) => StoryProject) => {
    setProject((prev) => {
      if (!prev) return prev;
      setUndoStack((u) => [...u.slice(-19), prev]);
      setRedoStack([]);
      return updater(prev);
    });
  };

  const undo = () => {
    if (undoStack.length === 0 || !project) return;
    const prev = undoStack[undoStack.length - 1];
    setUndoStack((u) => u.slice(0, -1));
    setRedoStack((r) => [...r, project]);
    setProject(prev);
    setStatus('Undid change');
  };

  const redo = () => {
    if (redoStack.length === 0 || !project) return;
    const nxt = redoStack[redoStack.length - 1];
    setRedoStack((r) => r.slice(0, -1));
    setUndoStack((u) => [...u, project]);
    setProject(nxt);
    setStatus('Redid change');
  };

  const updateScene = (updater: (s: SceneData) => SceneData) => {
    commitProject((prev) => ({
      ...prev,
      scenes: prev.scenes.map((s, i) => (i === sceneIdx ? updater(s) : s)),
    }));
  };

  const splitAtPlayhead = () => {
    if (currentTime <= 0.3 || currentTime >= scene.duration - 0.3) {
      setStatus('Move playhead away from edges to split');
      return;
    }
    const partA = { ...sliceScene(scene, 0, currentTime), id: `${scene.id}-a`, title: `${scene.title} (Part 1)` };
    const partB = { ...sliceScene(scene, currentTime, scene.duration), id: `${scene.id}-b`, title: `${scene.title} (Part 2)` };
    setProject((prev) => {
      if (!prev) return prev;
      const next = [...prev.scenes];
      next.splice(sceneIdx, 1, partA, partB);
      return { ...prev, scenes: next };
    });
    setIsPlaying(false);
    setFrame(0);
    setStatus(`Split at ${formatTimecode(currentTime)}`);
  };

  const trimStartAtPlayhead = () => {
    if (currentTime <= 0.1 || currentTime >= scene.duration - 0.3) {
      setStatus('Move playhead inside scene to trim start');
      return;
    }
    updateScene((s) => sliceScene(s, currentTime, s.duration));
    setIsPlaying(false);
    seekTo(0);
    setStatus(`Trimmed start by ${currentTime.toFixed(2)}s`);
  };

  const trimEndAtPlayhead = () => {
    if (currentTime <= 0.3 || currentTime >= scene.duration - 0.1) {
      setStatus('Move playhead inside scene to trim end');
      return;
    }
    const cutFrame = Math.round(currentTime * fps);
    updateScene((s) => sliceScene(s, 0, currentTime));
    setIsPlaying(false);
    seekTo(Math.max(0, cutFrame - 1));
    setStatus(`Trimmed end to ${currentTime.toFixed(2)}s`);
  };

  const duplicateScene = () => {
    const copy = { ...scene, id: `${scene.id}-copy-${Date.now().toString().slice(-4)}`, title: `${scene.title} (Copy)` };
    setProject((prev) => {
      if (!prev) return prev;
      const next = [...prev.scenes];
      next.splice(sceneIdx + 1, 0, copy);
      return { ...prev, scenes: next };
    });
    setSceneIdx(sceneIdx + 1);
    setFrame(0);
    setStatus('Duplicated scene');
  };

  const deleteScene = () => {
    if (project.scenes.length <= 1) {
      setStatus('Cannot delete the only scene');
      return;
    }
    setProject((prev) => {
      if (!prev) return prev;
      return { ...prev, scenes: prev.scenes.filter((_, i) => i !== sceneIdx) };
    });
    setSceneIdx(Math.max(0, sceneIdx - 1));
    setFrame(0);
    setStatus('Deleted scene');
  };

  const moveScene = (dir: -1 | 1) => {
    const target = sceneIdx + dir;
    if (target < 0 || target >= project.scenes.length) return;
    setProject((prev) => {
      if (!prev) return prev;
      const next = [...prev.scenes];
      const [item] = next.splice(sceneIdx, 1);
      next.splice(target, 0, item);
      return { ...prev, scenes: next };
    });
    setSceneIdx(target);
    setFrame(0);
    setStatus(`Moved scene to position ${target + 1}`);
  };

  const scrubFromPointer = (clientX: number) => {
    if (!trackAreaRef.current) return;
    const rect = trackAreaRef.current.getBoundingClientRect();
    const ratio = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
    seekTo(ratio * (totalFrames - 1));
  };

  const saveProject = async (): Promise<boolean> => {
    try {
      setStatus('Saving...');
      const res = await fetch('/api/project', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(project),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        setStatus(`Save failed: ${data.error || res.statusText}`);
        return false;
      }
      setStatus('Saved');
      return true;
    } catch (err) {
      setStatus(`Save failed: ${err instanceof Error ? err.message : String(err)}`);
      return false;
    }
  };

  const switchEngine = async (nextEngine: 'auto' | 'threejs' | 'fast_canvas' | 'remotion') => {
    setRenderEngine(nextEngine);
    try {
      const res = await fetch('/api/engine', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ engine: nextEngine }),
      });
      const data = await res.json();
      if (res.ok && data.ok) {
        setActiveEngineLabel(data.activeEngine || nextEngine);
        setStatus(`Render engine set to ${data.requestedEngine} (active: ${data.activeEngine})`);
      } else {
        setStatus(`Engine switch failed: ${data.error || res.statusText}`);
      }
    } catch (err) {
      setStatus(`Engine switch failed: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const exportVideo = async () => {
    if (isExporting) return;
    const saved = await saveProject();
    if (!saved) return;
    setIsExporting(true);
    setStatus(`Exporting ${exportQuality.toUpperCase()} (${renderEngine})...`);
    try {
      const res = await fetch('/api/export', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ quality: exportQuality, aspect: project.aspect, engine: renderEngine }),
      });
      const data = await res.json();
      if (data.cancelled) {
        setStatus('Export cancelled');
      } else if (!res.ok || !data.ok) {
        setStatus(`Export failed: ${data.error || res.statusText}`);
      } else {
        setStatus(`Exported: ${data.video}`);
      }
    } catch (err) {
      setStatus(`Export failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsExporting(false);
    }
  };

  const cancelExport = async () => {
    try {
      await fetch('/api/export/cancel', { method: 'POST' });
      setStatus('Cancelling export...');
    } catch {
      // Ignore network errors on cancel
    }
  };

  const auditionVoice = async (voiceId: string, sampleText?: string) => {
    if (!voiceId || isAuditioning) return;
    setIsAuditioning(true);
    setStatus(`Auditioning ${voiceId}...`);
    try {
      const res = await fetch('/api/voices/audition', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          voice: voiceId,
          text: sampleText || 'नमस्ते! मैं इस कहानी की आवाज़ हूँ। सुनिए और बताइए कैसी लगी।',
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        setStatus(`Audition failed: ${data.error || res.statusText}`);
      } else {
        setAuditionPlayer({ voice: voiceId, url: `${data.wavUrl}?t=${Date.now()}` });
        setStatus(`Playing sample: ${voiceId}`);
      }
    } catch (err) {
      setStatus(`Audition failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsAuditioning(false);
    }
  };

  const detectStoryVoices = async () => {
    if (!storyDraft.trim()) return;
    setStatus('Detecting story characters for voice casting...');
    try {
      const res = await fetch('/api/voices/cast', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ story: storyDraft, stylePreset: project.stylePreset || 'indian-2d-katha' }),
      });
      const data = await res.json();
      if (res.ok && data.ok && Array.isArray(data.characters)) {
        setStoryCast(data.characters);
        const initial: Record<string, string> = {};
        for (const ch of data.characters) {
          initial[ch.id] = storyVoices[ch.id] || ch.recommendedVoice;
        }
        setStoryVoices(initial);
        setStatus(`Detected ${data.characters.length} roles. Pick voices below, then generate!`);
      } else {
        setStatus(`Voice detection failed: ${data.error || res.statusText}`);
      }
    } catch (err) {
      setStatus(`Voice detection failed: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const generateFullAnimation = async () => {
    if (!storyDraft.trim() || isGenerating) return;
    setIsGenerating(true);
    setStatus('Generating full story project...');
    try {
      const res = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          story: storyDraft,
          title: project.title,
          stylePreset: project.stylePreset || 'indian-2d-katha',
          mode: project.mode || 'automatic',
          quality: exportQuality,
          aspect: project.aspect,
          engine: renderEngine,
          voices: storyVoices,
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        setStatus(`Generate failed: ${data.error || res.statusText}`);
      } else {
        const loaded = await fetch('/api/project').then(r => { if (!r.ok) throw new Error('Could not load generated project'); return r.json(); });
        setProject(loaded); setSceneIdx(0); setFrame(0); setIsPlaying(false);
        setSelectedChar(Object.keys(loaded.characters)[0] || ''); setSelectedBone('');
        setUndoStack([]); setRedoStack([]);
        setStatus(`Generated and rendered: ${data.projectDir}`);
      }
    } catch (err) {
      setStatus(`Generate failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsGenerating(false);
    }
  };

  const barCount = Math.min(140, Math.max(60, scene.envelope.length));
  const waveBars = Array.from({ length: barCount }, (_, i) => {
    const idx = Math.min(scene.envelope.length - 1, Math.floor((i / barCount) * scene.envelope.length));
    return scene.envelope[idx] ?? 0;
  });

  const rulerTicks = Array.from({ length: Math.max(2, Math.floor(scene.duration) + 1) }, (_, sec) => sec);

  return (
    <div
      onMouseMove={(e) => {
        if (isDraggingPlayhead) scrubFromPointer(e.clientX);
      }}
      onMouseUp={() => setIsDraggingPlayhead(false)}
      style={{ display: 'flex', flexDirection: 'column', height: '100vh', width: '100vw', overflow: 'hidden', background: '#090c12', color: '#e2e8f0', userSelect: 'none' }}
    >
      {/* Top Studio Bar */}
      <header
        style={{
          height: 48,
          flexShrink: 0,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 16px',
          borderBottom: '1px solid #1c2333',
          background: '#10141f',
          boxSizing: 'border-box',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <img src="/logo.png" alt="StoryCutout" style={{ width: 28, height: 28, borderRadius: 6, objectFit: 'cover' }} />
            <strong style={{ fontSize: 15, color: '#f8fafc', whiteSpace: 'nowrap' }}>StoryCutout Studio</strong>
          </div>
          <span style={{ color: '#334155' }}>|</span>
          <span style={{ fontSize: 13, color: '#cbd5e1', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {project.title}
          </span>
          <span style={{ fontSize: 11, padding: '2px 8px', borderRadius: 4, background: '#1a2234', color: '#94a3b8', whiteSpace: 'nowrap' }}>
            {dims.width}Ã—{dims.height} Â· {fps}fps Â· {formatTimecode(totalProjectDuration)}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexShrink: 0 }}>
          <span style={{ fontSize: 12, color: status.includes('failed') || status.startsWith('Error') ? '#f87171' : '#34d399', marginRight: 6 }}>
            {status}
          </span>
          <button onClick={undo} disabled={undoStack.length === 0} style={btnTransport} title="Undo">Undo</button>
          <button onClick={redo} disabled={redoStack.length === 0} style={btnTransport} title="Redo">Redo</button>
          <select
            value={project.mode || 'director'}
            onChange={(e) => commitProject((p) => ({ ...p, mode: e.target.value as ProductionMode }))}
            style={selectStyle}
          >
            <option value="director">Director Mode</option>
            <option value="automatic">Automatic Mode</option>
          </select>
          <select
            value={project.stylePreset || 'indian-2d-katha'}
            onChange={(e) => commitProject((p) => ({ ...p, stylePreset: e.target.value as StylePresetId }))}
            style={selectStyle}
          >
            <option value="indian-2d-katha">Indian 2D Katha</option>
            <option value="tholu-mythological">Tholu Mythological</option>
            <option value="vector-suspense">Vector Suspense</option>
          </select>
          <select
            value={project.aspect}
            onChange={(e) => commitProject((p) => ({ ...p, aspect: e.target.value as AspectRatio }))}
            style={selectStyle}
          >
            <option value="9:16">9:16 Vertical</option>
            <option value="16:9">16:9 Landscape</option>
            <option value="1:1">1:1 Square</option>
          </select>
          <select
            value={exportQuality}
            onChange={(e) => setExportQuality(e.target.value as QualityPreset)}
            style={selectStyle}
          >
            <option value="preview">Preview</option>
            <option value="hd">Full HD 1080p</option>
            <option value="4k">4K Ultra 2160p</option>
            <option value="8k">8K Master</option>
          </select>
          <select
            title={`Render Engine${activeEngineLabel ? ` (resolved: ${activeEngineLabel})` : ''}`}
            value={renderEngine}
            onChange={(e) => switchEngine(e.target.value as 'auto' | 'threejs' | 'fast_canvas' | 'remotion')}
            style={selectStyle}
          >
            <option value="auto">Engine: Auto</option>
            <option value="threejs">Engine: Three.js</option>
            <option value="fast_canvas">Engine: Fast Canvas</option>
            <option value="remotion">Engine: Remotion</option>
          </select>
          <button onClick={saveProject} style={btnSecondary} disabled={isExporting}>
            Save
          </button>
          {isExporting ? (
            <button onClick={cancelExport} style={{ ...btnPrimary, background: '#ef4444', color: '#fff' }}>
              Cancel Export
            </button>
          ) : (
            <button onClick={exportVideo} style={btnPrimary}>
              Export MP4
            </button>
          )}
        </div>
      </header>

      {/* Middle Area: Program Monitor + Inspector */}
      <div style={{ display: 'flex', flex: 1, minHeight: 0, overflow: 'hidden' }}>
        {/* Program Monitor */}
        <div style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column', padding: 10, gap: 8, background: '#090c12' }}>
          <div style={{ flex: 1, minHeight: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#05070b', borderRadius: 8, border: '1px solid #1a2130', padding: 8, position: 'relative' }}>
            <Player
              ref={playerRef}
              component={StoryScene}
              inputProps={{
                scene,
                characters: project.characters,
                audioSrc: scene.audioFile ? `/${scene.audioFile}` : undefined,
                assetBaseUrl: '/',
                selectedCharId: activeChar,
                selectedBoneId: activeBoneId,
                onSelectBone: (cid: string, bid: string) => {
                  setSelectedChar(cid);
                  setSelectedBone(bid);
                  setActiveTab('character');
                },
              }}
              durationInFrames={totalFrames}
              fps={fps}
              compositionWidth={dims.width}
              compositionHeight={dims.height}
              initiallyMuted={isMuted}
              style={{ maxHeight: '100%', maxWidth: '100%', aspectRatio: `${dims.width}/${dims.height}`, borderRadius: 4 }}
            />
          </div>

          {/* Transport Bar */}
          <div style={{ height: 38, flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: '#10141f', border: '1px solid #1c2333', borderRadius: 6, padding: '0 12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
              <button onClick={() => seekTo(0)} style={btnTransport} title="Start (Home)">|â—€</button>
              <button onClick={() => seekTo(frame - 1)} style={btnTransport} title="Prev Frame (Left)">â—€ -1f</button>
              <button onClick={togglePlay} style={{ ...btnPrimary, padding: '4px 14px', fontSize: 12 }} title="Play/Pause (Space)">
                {isPlaying ? 'Pause' : 'Play'}
              </button>
              <button onClick={() => seekTo(frame + 1)} style={btnTransport} title="Next Frame (Right)">+1f â–¶</button>
              <button onClick={() => seekTo(totalFrames - 1)} style={btnTransport} title="End (End)">â–¶|</button>
              <button onClick={() => setIsMuted(!isMuted)} style={{ ...btnTransport, marginLeft: 6 }}>
                {isMuted ? 'Muted' : 'Audio On'}
              </button>
            </div>

            <div style={{ fontFamily: 'Consolas, monospace', fontSize: 12, color: '#fbbf24' }}>
              {formatTimecode(currentTime)} <span style={{ color: '#64748b' }}>/ {formatTimecode(scene.duration)}</span>
              <span style={{ color: '#94a3b8', marginLeft: 10 }}>
                F {frame}/{totalFrames - 1}
              </span>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11, color: '#94a3b8' }}>
              <span>Zoom</span>
              <input
                type="range"
                min={1}
                max={4}
                step={0.5}
                value={timelineZoom}
                onChange={(e) => setTimelineZoom(Number(e.target.value))}
                style={{ width: 76 }}
              />
              <span style={{ minWidth: 24 }}>{timelineZoom}x</span>
            </div>
          </div>
        </div>

        {/* Right Inspector Panel (Fixed 340px, zero horizontal clipping) */}
        <aside style={{ width: 340, flexShrink: 0, borderLeft: '1px solid #1c2333', background: '#10141f', display: 'flex', flexDirection: 'column', minHeight: 0, boxSizing: 'border-box' }}>
          <div style={{ display: 'flex', borderBottom: '1px solid #1c2333', flexShrink: 0 }}>
            {(
              [
                ['scene', 'Scene'],
                ['character', 'Rig / Char'],
                ['subtitles', 'Subtitles'],
                ['story', 'Generate'],
              ] as [InspectorTab, string][]
            ).map(([key, label]) => (
              <button
                key={key}
                onClick={() => setActiveTab(key)}
                style={{
                  flex: 1,
                  padding: '10px 6px',
                  background: activeTab === key ? '#171d2c' : 'transparent',
                  color: activeTab === key ? '#fbbf24' : '#94a3b8',
                  border: 'none',
                  borderBottom: activeTab === key ? '2px solid #f59e0b' : '2px solid transparent',
                  cursor: 'pointer',
                  fontSize: 12,
                  fontWeight: 600,
                }}
              >
                {label}
              </button>
            ))}
          </div>

          <div style={{ padding: 12, overflowY: 'auto', flex: 1, display: 'flex', flexDirection: 'column', gap: 12, boxSizing: 'border-box' }}>
            {activeTab === 'scene' && (
              <>
                <label style={labelStyle}>
                  Scene Title
                  <input
                    value={scene.title}
                    onChange={(e) => updateScene((s) => ({ ...s, title: e.target.value }))}
                    style={inputStyle}
                  />
                </label>
                <label style={labelStyle}>
                  Sky Background
                  <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginTop: 4 }}>
                    <input
                      type="color"
                      value={scene.sky || '#352C5A'}
                      onChange={(e) => updateScene((s) => ({ ...s, sky: e.target.value }))}
                      style={{ width: 40, height: 28, background: 'none', border: 'none', cursor: 'pointer' }}
                    />
                    <span style={{ fontSize: 12, color: '#94a3b8', fontFamily: 'monospace' }}>{scene.sky || '#352C5A'}</span>
                  </div>
                </label>
                <label style={labelStyle}>
                  Ambient Effect
                  <select
                    value={scene.ambient || 'none'}
                    onChange={(e) => updateScene((s) => ({ ...s, ambient: e.target.value as AmbientEffect }))}
                    style={inputStyle}
                  >
                    <option value="none">None</option>
                    <option value="fireflies">Fireflies</option>
                    <option value="stars">Stars</option>
                    <option value="rain">Rain</option>
                    <option value="snow">Snow</option>
                    <option value="sparkles">Sparkles</option>
                  </select>
                </label>
                <label style={labelStyle}>
                  Background Image / SVG Path
                  <input
                    placeholder="assets/bg_scene1.svg or .png"
                    value={scene.backgroundImage || scene.backdropSvg || ''}
                    onChange={(e) => updateScene((s) => ({ ...s, backgroundImage: e.target.value || undefined, backdropSvg: undefined }))}
                    style={inputStyle}
                  />
                </label>
                <label style={labelStyle}>
                  External Video Clip Path (MP4)
                  <input
                    placeholder="assets/clip1.mp4"
                    value={scene.videoClip || ''}
                    onChange={(e) => updateScene((s) => ({ ...s, videoClip: e.target.value || undefined }))}
                    style={inputStyle}
                  />
                </label>
                <div style={{ borderTop: '1px solid #1c2333', paddingTop: 8 }}>
                  <div style={{ fontSize: 11, fontWeight: 700, color: '#94a3b8', marginBottom: 6 }}>4-Plane Parallax & Depth</div>
                  <label style={labelStyle}>
                    Far Sky/Hills Layer
                    <input
                      placeholder="04_backgrounds/.../far.svg"
                      value={scene.layers?.far || ''}
                      onChange={(e) => updateScene((s) => ({ ...s, layers: { ...s.layers, far: e.target.value || undefined } }))}
                      style={inputStyle}
                    />
                  </label>
                  <label style={{ ...labelStyle, marginTop: 6 }}>
                    Near Foreground Occlusion
                    <input
                      placeholder="04_backgrounds/.../near_foreground.svg"
                      value={scene.layers?.nearForeground || ''}
                      onChange={(e) => updateScene((s) => ({ ...s, layers: { ...s.layers, nearForeground: e.target.value || undefined } }))}
                      style={inputStyle}
                    />
                  </label>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, marginTop: 6 }}>
                    <label style={labelStyle}>
                      BG DOF Blur ({scene.layers?.blurAmount ?? 0}px)
                      <input
                        type="range"
                        min={0}
                        max={12}
                        step={1}
                        value={scene.layers?.blurAmount ?? 0}
                        onChange={(e) => updateScene((s) => ({ ...s, layers: { ...s.layers, blurAmount: Number(e.target.value) } }))}
                        style={{ width: '100%' }}
                      />
                    </label>
                    <label style={labelStyle}>
                      Vignette ({(scene.layers?.vignette ?? 0).toFixed(2)})
                      <input
                        type="range"
                        min={0}
                        max={0.9}
                        step={0.05}
                        value={scene.layers?.vignette ?? 0}
                        onChange={(e) => updateScene((s) => ({ ...s, layers: { ...s.layers, vignette: Number(e.target.value) } }))}
                        style={{ width: '100%' }}
                      />
                    </label>
                  </div>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                  <label style={labelStyle}>
                    Zoom Start
                    <input
                      type="number"
                      step="0.02"
                      value={scene.camera?.zoomStart ?? 1}
                      onChange={(e) => updateScene((s) => ({ ...s, camera: { ...s.camera, zoomStart: Number(e.target.value) } }))}
                      style={inputStyle}
                    />
                  </label>
                  <label style={labelStyle}>
                    Zoom End
                    <input
                      type="number"
                      step="0.02"
                      value={scene.camera?.zoomEnd ?? 1.05}
                      onChange={(e) => updateScene((s) => ({ ...s, camera: { ...s.camera, zoomEnd: Number(e.target.value) } }))}
                      style={inputStyle}
                    />
                  </label>
                  <label style={labelStyle}>
                    Pan X (px)
                    <input
                      type="number"
                      step="10"
                      value={scene.camera?.panX ?? 0}
                      onChange={(e) => updateScene((s) => ({ ...s, camera: { ...s.camera, panX: Number(e.target.value) } }))}
                      style={inputStyle}
                    />
                  </label>
                  <label style={labelStyle}>
                    Pan Y (px)
                    <input
                      type="number"
                      step="10"
                      value={scene.camera?.panY ?? 0}
                      onChange={(e) => updateScene((s) => ({ ...s, camera: { ...s.camera, panY: Number(e.target.value) } }))}
                      style={inputStyle}
                    />
                  </label>
                </div>
              </>
            )}

            {activeTab === 'character' && activeChar && (
              <>
                <label style={labelStyle}>
                  Character
                  <select value={activeChar} onChange={(e) => setSelectedChar(e.target.value)} style={inputStyle}>
                    {castIds.map((cid) => (
                      <option key={cid} value={cid}>
                        {project.characters[cid]?.name || cid}
                      </option>
                    ))}
                  </select>
                </label>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                  <label style={labelStyle}>
                    Pos X ({(placement.x ?? 0.5).toFixed(2)})
                    <input
                      type="range"
                      min={0.1}
                      max={0.9}
                      step={0.01}
                      value={placement.x ?? 0.5}
                      onChange={(e) =>
                        updateScene((s) => ({
                          ...s,
                          placements: { ...s.placements, [activeChar]: { ...placement, x: Number(e.target.value) } },
                        }))
                      }
                      style={{ width: '100%' }}
                    />
                  </label>
                  <label style={labelStyle}>
                    Pos Y ({(placement.y ?? 0.6).toFixed(2)})
                    <input
                      type="range"
                      min={0.3}
                      max={0.85}
                      step={0.01}
                      value={placement.y ?? 0.6}
                      onChange={(e) =>
                        updateScene((s) => ({
                          ...s,
                          placements: { ...s.placements, [activeChar]: { ...placement, y: Number(e.target.value) } },
                        }))
                      }
                      style={{ width: '100%' }}
                    />
                  </label>
                  <label style={labelStyle}>
                    Scale ({(placement.scale ?? 1).toFixed(2)}x)
                    <input
                      type="range"
                      min={0.5}
                      max={1.6}
                      step={0.05}
                      value={placement.scale ?? 1}
                      onChange={(e) =>
                        updateScene((s) => ({
                          ...s,
                          placements: { ...s.placements, [activeChar]: { ...placement, scale: Number(e.target.value) } },
                        }))
                      }
                      style={{ width: '100%' }}
                    />
                  </label>
                  <label style={labelStyle}>
                    From X ({(placement.fromX ?? placement.x ?? 0.5).toFixed(2)})
                    <input
                      type="range"
                      min={0.05}
                      max={0.95}
                      step={0.01}
                      value={placement.fromX ?? placement.x ?? 0.5}
                      onChange={(e) =>
                        updateScene((s) => ({
                          ...s,
                          placements: { ...s.placements, [activeChar]: { ...placement, fromX: Number(e.target.value) } },
                        }))
                      }
                      style={{ width: '100%' }}
                    />
                  </label>
                  <label style={labelStyle}>
                    From Y ({(placement.fromY ?? placement.y ?? 0.6).toFixed(2)})
                    <input
                      type="range"
                      min={0.25}
                      max={0.90}
                      step={0.01}
                      value={placement.fromY ?? placement.y ?? 0.6}
                      onChange={(e) =>
                        updateScene((s) => ({
                          ...s,
                          placements: { ...s.placements, [activeChar]: { ...placement, fromY: Number(e.target.value) } },
                        }))
                      }
                      style={{ width: '100%' }}
                    />
                  </label>
                  <label style={labelStyle}>
                    Facing Direction
                    <select
                      value={placement.facing ?? 'right'}
                      onChange={(e) =>
                        updateScene((s) => ({
                          ...s,
                          placements: { ...s.placements, [activeChar]: { ...placement, facing: e.target.value as 'left' | 'right' } },
                        }))
                      }
                      style={inputStyle}
                    >
                      <option value="right">Right</option>
                      <option value="left">Left</option>
                    </select>
                  </label>
                  <label style={labelStyle}>
                    Pose
                    <select
                      value={placement.pose ?? 'idle'}
                      onChange={(e) =>
                        updateScene((s) => ({
                          ...s,
                          placements: { ...s.placements, [activeChar]: { ...placement, pose: e.target.value as PoseMood } },
                        }))
                      }
                      style={inputStyle}
                    >
                      <option value="idle">Idle</option>
                      <option value="happy">Happy</option>
                      <option value="pointing">Pointing</option>
                      <option value="surprised">Surprised</option>
                      <option value="sad">Sad</option>
                      <option value="angry">Angry</option>
                      <option value="thinking">Thinking</option>
                      <option value="scared">Scared</option>
                      <option value="shocked">Shocked</option>
                    </select>
                  </label>
                  <label style={labelStyle}>
                    Pose State
                    <select
                      value={placement.poseState ?? 'stand'}
                      onChange={(e) =>
                        updateScene((s) => ({
                          ...s,
                          placements: { ...s.placements, [activeChar]: { ...placement, poseState: e.target.value as PoseState } },
                        }))
                      }
                      style={inputStyle}
                    >
                      <option value="stand">Standing</option>
                      <option value="walk">Walking</option>
                      <option value="sit">Sitting</option>
                      <option value="lie">Lying</option>
                      <option value="peek">Peeking</option>
                      <option value="submerged_water">In Water</option>
                    </select>
                  </label>
                </div>

                <div style={{ borderTop: '1px solid #1c2333', paddingTop: 10 }}>
                  <div style={{ fontSize: 12, fontWeight: 600, color: '#34d399', marginBottom: 6 }}>
                    Voice Studio ({activeCharConfig?.name || activeChar})
                  </div>
                  <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
                    <select
                      value={activeCharConfig?.voice || 'kokoro_blend:hero_young'}
                      onChange={(e) => {
                        const vid = e.target.value;
                        const entry = voiceCatalog.find((v) => v.id === vid);
                        commitProject((p) => ({
                          ...p,
                          characters: {
                            ...p.characters,
                            [activeChar]: {
                              ...p.characters[activeChar],
                              voice: vid,
                              pitch: entry ? entry.defaultPitch : (p.characters[activeChar]?.pitch ?? 0),
                              speed: entry ? entry.defaultSpeed : (p.characters[activeChar]?.speed ?? 1),
                            },
                          },
                        }));
                      }}
                      style={{ ...inputStyle, flex: 1, marginTop: 0 }}
                    >
                      {voiceCatalog.length > 0 ? (
                        voiceCatalog.map((v) => (
                          <option key={v.id} value={v.id} disabled={!v.installed}>
                            {v.label} {v.installed ? '' : '(Not installed)'}
                          </option>
                        ))
                      ) : (
                        <option value={activeCharConfig?.voice || 'kokoro:hf_alpha'}>
                          {activeCharConfig?.voice || 'kokoro:hf_alpha'}
                        </option>
                      )}
                    </select>
                    <button
                      onClick={() => auditionVoice(activeCharConfig?.voice || 'kokoro:hf_alpha')}
                      disabled={isAuditioning}
                      style={{ ...btnTransport, padding: '6px 8px', whiteSpace: 'nowrap' }}
                      title="Play Hindi voice sample"
                    >
                      ▶ Test
                    </button>
                  </div>
                  {auditionPlayer && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 3, background: '#10141f', padding: 6, borderRadius: 4, marginTop: 6 }}>
                      <span style={{ fontSize: 10, color: '#94a3b8' }}>Preview: {auditionPlayer.voice}</span>
                      <audio controls autoPlay src={auditionPlayer.url} style={{ width: '100%', height: 28 }} />
                    </div>
                  )}
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, marginTop: 6 }}>
                    <label style={labelStyle}>
                      Pitch ({(activeCharConfig?.pitch ?? 0).toFixed(1)})
                      <input
                        type="range"
                        min={-8}
                        max={8}
                        step={0.5}
                        value={activeCharConfig?.pitch ?? 0}
                        onChange={(e) =>
                          commitProject((p) => ({
                            ...p,
                            characters: {
                              ...p.characters,
                              [activeChar]: { ...p.characters[activeChar], pitch: Number(e.target.value) },
                            },
                          }))
                        }
                        style={{ width: '100%' }}
                      />
                    </label>
                    <label style={labelStyle}>
                      Speed ({(activeCharConfig?.speed ?? 1).toFixed(2)}x)
                      <input
                        type="range"
                        min={0.7}
                        max={1.4}
                        step={0.02}
                        value={activeCharConfig?.speed ?? 1}
                        onChange={(e) =>
                          commitProject((p) => ({
                            ...p,
                            characters: {
                              ...p.characters,
                              [activeChar]: { ...p.characters[activeChar], speed: Number(e.target.value) },
                            },
                          }))
                        }
                        style={{ width: '100%' }}
                      />
                    </label>
                  </div>
                </div>

                {rigBones.length > 0 && (
                  <div style={{ borderTop: '1px solid #1c2333', paddingTop: 10 }}>
                    <div style={{ fontSize: 12, fontWeight: 600, color: '#60a5fa', marginBottom: 6 }}>
                      Bone & Joint Rig Editor ({rigBones.length} bones)
                    </div>
                    <label style={labelStyle}>
                      Selected Bone
                      <select value={activeBoneId} onChange={(e) => setSelectedBone(e.target.value)} style={inputStyle}>
                        {rigBones.map((b) => (
                          <option key={b.id} value={b.id}>
                            {b.id} ({b.parentBone ? `parent: ${b.parentBone}` : 'root'})
                          </option>
                        ))}
                      </select>
                    </label>
                    <label style={{ ...labelStyle, marginTop: 6 }}>
                      Bone Rotation ({(placement.boneRotations?.[activeBoneId] ?? 0).toFixed(0)}Â°)
                      <input
                        type="range"
                        min={activeBoneObj?.minAngle ?? -160}
                        max={activeBoneObj?.maxAngle ?? 160}
                        step={1}
                        value={interpolateKeyframes(scene.keyframes, activeChar, currentTime)?.boneRotations?.[activeBoneId] ?? placement.boneRotations?.[activeBoneId] ?? 0}
                        onChange={(e) =>
                          updateScene((s) => setBoneRotation(s, activeChar, currentTime, activeBoneId, Number(e.target.value)))
                        }
                        style={{ width: '100%' }}
                      />
                    </label>
                    <button
                      onClick={() =>
                        updateScene((s) => savePose(s, {
                          ...interpolateKeyframes(s.keyframes, activeChar, currentTime),
                          time: currentTime, who: activeChar,
                          boneRotations: { ...placement.boneRotations, ...interpolateKeyframes(s.keyframes, activeChar, currentTime)?.boneRotations },
                        }))
                      }
                      style={{ ...btnSecondary, width: '100%', marginTop: 6, fontSize: 11 }}
                    >
                      Save Pose Keyframe @ {formatTimecode(currentTime)}
                    </button>
                  </div>
                )}

                <div style={{ borderTop: '1px solid #1c2333', paddingTop: 10 }}>
                  <div style={{ fontSize: 12, fontWeight: 600, color: '#fbbf24', marginBottom: 6 }}>
                    Add Mouth Keyframe @ {formatTimecode(currentTime)}
                  </div>
                  <div style={{ display: 'flex', gap: 5 }}>
                    {(['rest', 'wide', 'round', 'open'] as Exclude<MouthShape, 'auto'>[]).map((shape) => (
                      <button
                        key={shape}
                        onClick={() =>
                          updateScene((s) => ({
                            ...s,
                            mouthOverrides: [
                              ...(s.mouthOverrides || []),
                              { who: activeChar, start: currentTime, end: Number((currentTime + 0.25).toFixed(2)), shape },
                            ],
                          }))
                        }
                        style={{ ...btnTransport, flex: 1, textTransform: 'capitalize', padding: '5px 4px' }}
                      >
                        {shape}
                      </button>
                    ))}
                  </div>
                  <div style={{ marginTop: 8, display: 'flex', flexDirection: 'column', gap: 4 }}>
                    {(scene.mouthOverrides || []).map((ov, i) => (
                      <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 11, background: '#090c12', padding: '5px 8px', borderRadius: 5 }}>
                        <span style={{ cursor: 'pointer' }} onClick={() => seekTo(ov.start * fps)}>
                          <strong>{ov.who}</strong> Â· {ov.start}sâ€“{ov.end}s Â· <span style={{ color: '#f472b6' }}>{ov.shape}</span>
                        </span>
                        <button
                          onClick={() =>
                            updateScene((s) => ({
                              ...s,
                              mouthOverrides: (s.mouthOverrides || []).filter((_, idx) => idx !== i),
                            }))
                          }
                          style={{ background: 'none', border: 'none', color: '#f87171', cursor: 'pointer', fontSize: 11 }}
                        >
                          Remove
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )}

            {activeTab === 'subtitles' && (
              <>
                {scene.segments.map((seg, i) => (
                  <div key={i} style={{ background: '#090c12', border: '1px solid #1c2333', borderRadius: 6, padding: 8 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 5 }}>
                      <span style={{ fontSize: 12, fontWeight: 600, color: '#fbbf24' }}>{seg.displayName || seg.who}</span>
                      <button onClick={() => seekTo(seg.start * fps)} style={{ ...btnTransport, fontSize: 11, padding: '2px 7px' }}>
                        {formatTimecode(seg.start)} â€“ {formatTimecode(seg.end)}
                      </button>
                    </div>
                    <textarea
                      rows={2}
                      value={seg.text}
                      onChange={(e) =>
                        updateScene((s) => ({
                          ...s,
                          segments: s.segments.map((item, idx) => (idx === i ? { ...item, text: e.target.value } : item)),
                        }))
                      }
                      style={{ ...inputStyle, resize: 'vertical', marginTop: 0 }}
                    />
                  </div>
                ))}
              </>
            )}

            {activeTab === 'story' && (
              <>
                <div style={{ fontSize: 12, fontWeight: 700, color: '#fbbf24' }}>Autonomous Story-to-Animation</div>
                <textarea
                  rows={7}
                  placeholder="Paste Hindi, Hinglish, or English story here (e.g. Ramesh: Raat ko peepal ke paas koi hai!)..."
                  value={storyDraft}
                  onChange={(e) => setStoryDraft(e.target.value)}
                  style={{ ...inputStyle, resize: 'vertical' }}
                />
                <button
                  onClick={detectStoryVoices}
                  disabled={!storyDraft.trim()}
                  style={{ ...btnSecondary, width: '100%', padding: '7px 10px', fontSize: 12 }}
                >
                  1. Detect Characters & Choose Voices
                </button>
                {storyCast.length > 0 && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 6, background: '#090c12', border: '1px solid #1c2333', borderRadius: 6, padding: 8 }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: '#34d399' }}>Character Voice Casting</div>
                    {auditionPlayer && (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 3, background: '#10141f', padding: 6, borderRadius: 4 }}>
                        <span style={{ fontSize: 10, color: '#94a3b8' }}>Preview: {auditionPlayer.voice}</span>
                        <audio controls autoPlay src={auditionPlayer.url} style={{ width: '100%', height: 28 }} />
                      </div>
                    )}
                    {storyCast.map((ch) => (
                      <div key={ch.id} style={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
                        <span style={{ fontSize: 11, color: '#cbd5e1' }}>
                          {ch.name} ({ch.gender} · {ch.role})
                        </span>
                        <div style={{ display: 'flex', gap: 4 }}>
                          <select
                            value={storyVoices[ch.id] || ch.recommendedVoice}
                            onChange={(e) => setStoryVoices((prev) => ({ ...prev, [ch.id]: e.target.value }))}
                            style={{ ...inputStyle, flex: 1, marginTop: 0, fontSize: 11 }}
                          >
                            {(voiceCatalog.length > 0 ? voiceCatalog : ch.options).map((opt) => (
                              <option key={opt.id} value={opt.id} disabled={!opt.installed}>
                                {opt.label} {opt.installed ? '' : '(Install needed)'}
                              </option>
                            ))}
                          </select>
                          <button
                            onClick={() => auditionVoice(storyVoices[ch.id] || ch.recommendedVoice)}
                            disabled={isAuditioning}
                            style={{ ...btnTransport, padding: '4px 7px' }}
                            title="Test voice"
                          >
                            ▶
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
                <button
                  onClick={generateFullAnimation}
                  disabled={isGenerating || !storyDraft.trim()}
                  style={{ ...btnPrimary, width: '100%', padding: '10px 12px', fontSize: 13 }}
                >
                  {isGenerating ? 'GENERATING ANIMATION...' : '2. GENERATE FULL ANIMATION'}
                </button>
              </>
            )}
          </div>
        </aside>
      </div>

      {/* Bottom Enterprise Multi-Track Timeline (Always 100% Visible) */}
      <section style={{ height: 245, flexShrink: 0, borderTop: '1px solid #1c2333', background: '#0d111a', display: 'flex', flexDirection: 'column' }}>
        {/* Scene Tabs & Timeline Editing Tools Bar */}
        <div style={{ height: 36, flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, padding: '0 12px', borderBottom: '1px solid #1c2333', background: '#10141f' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, overflowX: 'auto', minWidth: 0 }}>
            <span style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', marginRight: 4 }}>Scenes</span>
            {project.scenes.map((s, i) => (
              <button
                key={s.id}
                onClick={() => {
                  setIsPlaying(false);
                  setSceneIdx(i);
                  setFrame(0);
                }}
                style={{
                  padding: '3px 10px',
                  borderRadius: 5,
                  border: i === sceneIdx ? '1px solid #f59e0b' : '1px solid #263044',
                  background: i === sceneIdx ? '#292116' : '#161c2c',
                  color: i === sceneIdx ? '#fde68a' : '#cbd5e1',
                  cursor: 'pointer',
                  fontSize: 12,
                  whiteSpace: 'nowrap',
                }}
              >
                {i + 1}. {s.title} ({s.duration.toFixed(1)}s)
              </button>
            ))}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexShrink: 0 }}>
            <button onClick={trimStartAtPlayhead} style={btnTransport} title="Trim scene start to playhead">
              [ Trim Start
            </button>
            <button onClick={splitAtPlayhead} style={{ ...btnTransport, borderColor: '#f59e0b', color: '#fde68a' }} title="Split scene at playhead">
              Split
            </button>
            <button onClick={trimEndAtPlayhead} style={btnTransport} title="Trim scene end to playhead">
              Trim End ]
            </button>
            <span style={{ color: '#334155' }}>|</span>
            <button onClick={() => moveScene(-1)} style={btnTransport} title="Move scene left">
              â—€ Move
            </button>
            <button onClick={() => moveScene(1)} style={btnTransport} title="Move scene right">
              Move â–¶
            </button>
            <button onClick={duplicateScene} style={btnTransport} title="Duplicate active scene">
              Duplicate
            </button>
            <button onClick={deleteScene} style={{ ...btnTransport, color: '#fca5a5' }} title="Delete active scene">
              Delete
            </button>
          </div>
        </div>

        {/* Multi-Track Scroll Container */}
        <div style={{ flex: 1, overflowX: 'auto', overflowY: 'hidden', display: 'flex' }}>
          {/* Sticky Left Track Headers */}
          <div style={{ width: 120, flexShrink: 0, borderRight: '1px solid #1c2333', background: '#10141f', display: 'flex', flexDirection: 'column', gap: 4, padding: '4px 8px', zIndex: 10 }}>
            <div style={{ height: 22, fontSize: 10, color: '#64748b', display: 'flex', alignItems: 'center', fontWeight: 600 }}>TIMECODE</div>
            <div style={{ ...trackHeader, color: '#60a5fa' }}>V1 Â· Video</div>
            <div style={{ ...trackHeader, color: '#f472b6' }}>V2 Â· Lip-Sync</div>
            <div style={{ ...trackHeader, color: '#a5b4fc' }}>T1 Â· Subtitles</div>
            <div style={{ ...trackHeader, height: 52, color: '#2dd4bf' }}>A1 Â· Audio</div>
          </div>

          {/* Full-Width Track Lanes */}
          <div
            ref={trackAreaRef}
            onMouseDown={(e) => {
              setIsDraggingPlayhead(true);
              scrubFromPointer(e.clientX);
            }}
            style={{
              flex: 1,
              minWidth: `calc(${timelineZoom * 100}% - 120px)`,
              position: 'relative',
              display: 'flex',
              flexDirection: 'column',
              gap: 4,
              padding: '4px 10px',
              cursor: 'pointer',
            }}
          >
            {/* Time Ruler */}
            <div style={{ height: 22, position: 'relative', borderBottom: '1px solid #1c2333' }}>
              {rulerTicks.map((sec) => {
                const leftPct = (sec / scene.duration) * 100;
                return (
                  <div
                    key={sec}
                    style={{
                      position: 'absolute',
                      left: `${leftPct}%`,
                      top: 0,
                      bottom: 0,
                      borderLeft: '1px solid #334155',
                      paddingLeft: 4,
                      fontSize: 10,
                      color: '#64748b',
                      display: 'flex',
                      alignItems: 'center',
                    }}
                  >
                    {sec}s
                  </div>
                );
              })}
            </div>

            {/* V1 Â· Video Clip */}
            <div style={trackLane}>
              <div
                style={{
                  width: '100%',
                  height: '100%',
                  background: 'linear-gradient(90deg, #1d3557, #274c77)',
                  border: '1px solid #3b82f6',
                  borderRadius: 4,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: '0 10px',
                  fontSize: 11,
                  color: '#dbeafe',
                  boxSizing: 'border-box',
                }}
              >
                <span>{scene.title}</span>
                <span style={{ opacity: 0.8 }}>
                  Zoom {(scene.camera?.zoomStart ?? 1).toFixed(2)}x â†’ {(scene.camera?.zoomEnd ?? 1.05).toFixed(2)}x
                </span>
              </div>
            </div>

            {/* V2 Â· Mouth Keyframes */}
            <div style={trackLane}>
              {(scene.mouthOverrides || []).map((ov, i) => {
                const left = (ov.start / scene.duration) * 100;
                const widthPct = Math.max(1.5, ((ov.end - ov.start) / scene.duration) * 100);
                return (
                  <div
                    key={i}
                    style={{
                      position: 'absolute',
                      left: `${left}%`,
                      width: `${widthPct}%`,
                      top: 2,
                      bottom: 2,
                      background: '#9d174d',
                      border: '1px solid #f472b6',
                      borderRadius: 3,
                      fontSize: 10,
                      color: '#fff',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      overflow: 'hidden',
                    }}
                  >
                    {ov.shape}
                  </div>
                );
              })}
            </div>

            {/* T1 Â· Subtitles */}
            <div style={trackLane}>
              {scene.segments.map((seg, i) => {
                const left = (seg.start / scene.duration) * 100;
                const widthPct = ((seg.end - seg.start) / scene.duration) * 100;
                return (
                  <div
                    key={i}
                    onClick={(e) => {
                      e.stopPropagation();
                      seekTo(seg.start * fps);
                      setActiveTab('subtitles');
                    }}
                    style={{
                      position: 'absolute',
                      left: `${left}%`,
                      width: `${widthPct}%`,
                      top: 2,
                      bottom: 2,
                      background: '#312e81',
                      border: '1px solid #818cf8',
                      borderRadius: 4,
                      padding: '0 8px',
                      fontSize: 11,
                      color: '#e0e7ff',
                      display: 'flex',
                      alignItems: 'center',
                      overflow: 'hidden',
                      whiteSpace: 'nowrap',
                      textOverflow: 'ellipsis',
                      boxSizing: 'border-box',
                    }}
                  >
                    {seg.displayName || seg.who}: {seg.text}
                  </div>
                );
              })}
            </div>

            {/* A1 Â· Audio Waveform */}
            <div style={{ ...trackLane, height: 52, background: '#081214', borderColor: '#134e4a', display: 'flex', alignItems: 'center', gap: 2, padding: '0 4px', boxSizing: 'border-box' }}>
              {waveBars.map((val, idx) => (
                <div
                  key={idx}
                  style={{
                    flex: 1,
                    height: `${Math.max(8, val * 88)}%`,
                    background: val > 0.15 ? '#2dd4bf' : '#115e59',
                    borderRadius: 2,
                  }}
                />
              ))}
            </div>

            {/* Playhead Overlay */}
            <div
              style={{
                position: 'absolute',
                left: `calc(10px + (100% - 20px) * ${playheadPct / 100})`,
                top: 4,
                bottom: 4,
                width: 2,
                background: '#f59e0b',
                boxShadow: '0 0 8px rgba(245, 158, 11, 0.9)',
                pointerEvents: 'none',
                zIndex: 15,
              }}
            >
              <div style={{ width: 10, height: 10, background: '#f59e0b', transform: 'translate(-4px, 0) rotate(45deg)' }} />
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};

const selectStyle: React.CSSProperties = {
  background: '#171d2c',
  color: '#f8fafc',
  border: '1px solid #2d3748',
  padding: '5px 8px',
  borderRadius: 6,
  fontSize: 12,
};

const btnPrimary: React.CSSProperties = {
  background: '#f59e0b',
  color: '#0f172a',
  border: 'none',
  padding: '6px 12px',
  borderRadius: 6,
  cursor: 'pointer',
  fontWeight: 700,
  fontSize: 12,
};

const btnSecondary: React.CSSProperties = {
  background: '#1e293b',
  color: '#f8fafc',
  border: '1px solid #334155',
  padding: '6px 12px',
  borderRadius: 6,
  cursor: 'pointer',
  fontWeight: 600,
  fontSize: 12,
};

const btnTransport: React.CSSProperties = {
  background: '#171d2c',
  color: '#e2e8f0',
  border: '1px solid #2a3346',
  padding: '4px 9px',
  borderRadius: 5,
  cursor: 'pointer',
  fontSize: 11,
};

const labelStyle: React.CSSProperties = {
  display: 'block',
  fontSize: 11,
  color: '#cbd5e1',
};

const inputStyle: React.CSSProperties = {
  width: '100%',
  marginTop: 4,
  padding: '6px 8px',
  borderRadius: 5,
  background: '#090c12',
  color: '#f8fafc',
  border: '1px solid #2a3346',
  fontSize: 12,
  boxSizing: 'border-box',
};

const trackHeader: React.CSSProperties = {
  height: 32,
  fontSize: 11,
  fontWeight: 600,
  display: 'flex',
  alignItems: 'center',
  background: '#151b29',
  padding: '0 8px',
  borderRadius: 4,
  boxSizing: 'border-box',
};

const trackLane: React.CSSProperties = {
  height: 32,
  position: 'relative',
  background: '#121724',
  border: '1px solid #1c2333',
  borderRadius: 4,
  overflow: 'hidden',
  boxSizing: 'border-box',
};
