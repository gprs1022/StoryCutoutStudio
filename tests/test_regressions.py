"""Behavioural regressions for installation, resume, audio timing and asset exports."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]
import knowledge
import project_store
import studio
import tts
from runtime_sync import seed_knowledge
from agents.orchestrator import ProductionOrchestrator
from agents.story_analysis import analyze_story_to_screenplay

STORY = 'Scene: Village Night Rain\nRamesh: Raat ko ghar lautna hai.\nMeera: Mere saath chalo.\n\nScene: Village Dawn Clear\nMeera: Hum surakshit hain.'


class Regressions(unittest.TestCase):
    def test_update_preserves_user_library_and_seeds_missing_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, dest = Path(tmp) / 'bundled', Path(tmp) / 'user'
            source.mkdir()
            (source / 'knowledge_index.json').write_text('{"entries": []}')
            (source / 'new-pose.json').write_text('{"angle": 5}')
            knowledge.record_asset_feedback('my-rig', 'character', 'Approved', kb_root=dest)
            ref = dest / 'character_references' / 'mine.json'
            ref.write_text('original')
            before = (dest / 'knowledge_index.json').read_bytes()
            seed_knowledge(source, dest)
            seed_knowledge(source, dest)
            self.assertEqual((dest / 'knowledge_index.json').read_bytes(), before)
            self.assertEqual(ref.read_text(), 'original')
            self.assertTrue((dest / 'new-pose.json').exists())

    def test_resume_renders_deferred_and_legacy_completed_exports(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch('agents.orchestrator.resolve_execution_plan', return_value={}), mock.patch.object(knowledge, 'record_asset_feedback'):
            pdir = project_store.create_project_tree('resume', base_dir=Path(tmp))
            state = ProductionOrchestrator(pdir).run_pipeline(STORY, execute_render=False, fps=24)
            self.assertEqual(state['tasks']['rendering']['status'], 'deferred')
            project = json.loads((pdir / 'project.json').read_text(encoding='utf-8'))
            self.assertEqual(project['fps'], 24)
            # Simulate an old checkpoint that falsely marked rendering completed.
            state['tasks']['rendering']['status'] = 'completed'
            (pdir / 'orchestrator_state.json').write_text(json.dumps(state))
            video = pdir / '14_final_export' / 'preview.mp4'
            def render(*args, **kwargs):
                video.write_bytes(b'fixture')
                return {'video': str(video), 'ok': True}
            with mock.patch.object(studio, 'render_project', side_effect=render) as exporter:
                result = ProductionOrchestrator(pdir).run_pipeline(STORY, execute_render=True, quality='preview')
                self.assertEqual(result['tasks']['rendering']['status'], 'completed')
                self.assertEqual(exporter.call_count, 1)
                ProductionOrchestrator(pdir).run_pipeline(STORY, execute_render=True, quality='preview')
                self.assertEqual(exporter.call_count, 1)

    def test_resume_restores_locations_and_lipsync(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch('agents.orchestrator.resolve_execution_plan', return_value={}), mock.patch.object(knowledge, 'record_asset_feedback'):
            for stop in ('background_generation', 'lipsync'):
                pdir = project_store.create_project_tree(stop, base_dir=Path(tmp))
                ProductionOrchestrator(pdir).run_pipeline(STORY, stop_after=stop)
                ProductionOrchestrator(pdir).run_pipeline(STORY)
                project = json.loads((pdir / 'project.json').read_text(encoding='utf-8'))
                self.assertTrue(project['locations'])
                for scene in project['scenes']:
                    self.assertTrue((pdir / scene['layers']['far']).is_file())
                    self.assertTrue(scene['segments'][0]['visemes'])

    def test_resolve_retimes_animation_and_keeps_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scene = {'id': 's1', 'duration': 10, 'segments': [{'id': 'a', 'who': 'hero', 'start': 1, 'end': 9}],
                     'shots': [{'start': 0, 'end': 10}], 'keyframes': [{'time': 9, 'who': 'hero'}],
                     'vfx': [{'start': 1, 'end': 9}], 'mouthOverrides': [{'start': 1, 'end': 9, 'shape': 'A'}]}
            data = {'schemaVersion': '3.0', 'projectId': 'keep-me', 'stylePreset': 'vector-suspense', 'characters': {}, 'scenes': [scene], 'audioMix': {'targetLufs': -16}, 'locations': {'village': {}}}
            path = root / 'project.json'
            path.write_text(json.dumps(data))
            seg = {'id': 'a', 'who': 'hero', 'start': .35, 'end': 1.5, 'text': 'hello', 'visemes': [{'start': .35, 'end': 1.5, 'shape': 'A'}], 'wordTimings': [{'word': 'hello', 'start': .35, 'end': 1.5}]}
            with mock.patch.object(studio, 'build_scene_audio', return_value={'duration': 2, 'segments': [seg], 'envelope': [0] * 60}):
                result = studio.resolve_project(path, root / 'out')
            self.assertEqual(result['projectId'], 'keep-me')
            self.assertEqual(result['audioMix'], data['audioMix'])
            self.assertEqual(result['scenes'][0]['keyframes'][0]['time'], 1.5)
            self.assertEqual(result['scenes'][0]['shots'][0]['end'], 2)
            self.assertEqual(result['scenes'][0]['vfx'][0]['start'], .35)
            self.assertEqual(result['scenes'][0]['segments'][0]['visemes'], seg['visemes'])

    def test_pcm_alignment_uses_actual_dialogue_boundaries(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(tts, 'synthesize_line', return_value=np.full(24000, 6000, dtype=np.int16)):
            root = Path(tmp)
            audio = tts.build_scene_audio({'id': 's1', 'lines': [{'who': 'hero', 'text': 'mala bolo'}, {'who': 'hero', 'text': 'phir bolo'}]}, {'hero': {'voice': 'test'}}, root, root / 'scene.wav')
            for seg in audio['segments']:
                self.assertTrue(seg['visemes'])
                self.assertTrue(seg['wordTimings'])
                self.assertGreaterEqual(min(v['start'] for v in seg['visemes']), seg['start'])
                self.assertLessEqual(max(v['end'] for v in seg['visemes']), seg['end'])
                self.assertEqual(seg['alignmentPrecision'], 'grapheme_energy')
            self.assertGreater(audio['segments'][1]['start'], audio['segments'][0]['end'])

    def test_edit_stages_nested_assets_and_cache_tracks_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('mid', 'head', 'mouth'):
                (root / f'{name}.svg').write_text('<svg/>')
            data = {'characters': {'hero': {'rigData': {'bones': [{'assetSvg': 'head.svg'}], 'visemes': {'A': 'mouth.svg'}}}}, 'scenes': [{'layers': {'mid': 'mid.svg'}}]}
            out = root / 'out'
            result = studio._stage_edited_resolved(copy.deepcopy(data), root, out)
            for name in ('mid', 'head', 'mouth'):
                self.assertTrue((out / 'assets' / f'{name}.svg').is_file())
            payload = {'project': {'characters': result['characters']}, 'scene': result['scenes'][0]}
            key = studio.compute_chunk_key(payload, out)
            (out / 'assets' / 'head.svg').write_text('<svg><circle r="8"/></svg>')
            changed = studio.compute_chunk_key(payload, out)
            self.assertNotEqual(key, changed)
            (out / 'assets' / 'mouth.svg').write_text('<svg><rect width="8"/></svg>')
            self.assertNotEqual(changed, studio.compute_chunk_key(payload, out))

    def test_explicit_scenes_keep_locations_weather_and_long_dialogue_blocks(self):
        story = 'Scene: Village Night Rain\nAmit: Hello.\nMeera: Hello.\nAmit: Come.\nMeera: Okay.\nScene: Interior Bedroom Dawn Clear\nMeera: Safe now.'
        result = analyze_story_to_screenplay(story)
        self.assertEqual(len(result['scenes']), 2)
        self.assertEqual(len(result['scenes'][0]['shots']), 4)
        self.assertEqual(result['scenes'][1]['weather'], 'clear')
        self.assertEqual(result['scenes'][1]['timeOfDay'], 'dawn')
        self.assertEqual(result['locations'][1]['kind'], 'interior')

    def test_narrated_action_story_generates_cutout_rigs_props_and_timed_acting(self):
        story = (
            "Scene: River Pond Night Mist\n"
            "कथावाचक: माधव नदी किनारे बैठकर गोल पत्थर देख रहा था।\n"
            "कथावाचक: माधव ने नाव की ओर रस्सी फेंकी और गोमती ने लालटेन झुकाई।\n"
            "गोमती: माधव, चप्पू चलाकर किनारे आ रही हूँ!\n"
            "Scene: Village Dawn Clear\n"
            "कथावाचक: दोनों सीढ़ियाँ चढ़कर घर पहुँचे और माँ ने गोमती के सिर पर हाथ रखा।\n"
        )
        with tempfile.TemporaryDirectory() as tmp, mock.patch('agents.orchestrator.resolve_execution_plan', return_value={}), mock.patch.object(knowledge, 'record_asset_feedback'):
            pdir = project_store.create_project_tree('neeli-action-regression', base_dir=Path(tmp))
            state = ProductionOrchestrator(pdir).run_pipeline(story, execute_render=False)
            self.assertEqual(state['status'], 'completed')
            project = json.loads((pdir / 'project.json').read_text(encoding='utf-8'))
            self.assertEqual(project['characters']['narrator']['visible'], False)
            self.assertIn('madhav', project['characters'])
            self.assertIn('gomti', project['characters'])
            self.assertEqual(project['characters']['madhav']['rig'], 'cutout')
            self.assertGreaterEqual(len(project['characters']['madhav']['rigData']['bones']), 32)
            # Narrated scenes must produce dense timed acting keyframes & movable props (never 0 keyframes)
            s1, s2 = project['scenes'][0], project['scenes'][1]
            self.assertGreater(len(s1['keyframes']), 10)
            self.assertGreater(len(s2['keyframes']), 6)
            prop_kinds = {p['kind'] for p in s1.get('props', [])}
            self.assertTrue({'boat', 'lantern', 'rope'}.issubset(prop_kinds))
            self.assertEqual(s1['placements']['gomti'].get('ridePropId'), 'boat')
            self.assertTrue(any(k.get('poseState') == 'sit' for k in s1['keyframes']))
            self.assertTrue(any(k.get('poseState') == 'climb' for k in s2['keyframes']))
            # Narrator voiceover must have zero character viseme cues; Gomti's dialogue must have visemes
            narr_seg = next(seg for seg in s1['segments'] if seg['who'] == 'narrator')
            gomti_seg = next(seg for seg in s1['segments'] if seg['who'] == 'gomti')
            self.assertEqual(narr_seg['visemes'], [])
            self.assertTrue(len(gomti_seg['visemes']) > 0)

    def test_engine_switch_persistence_and_quality_aliases(self):
        import config as cfg_mod

        self.assertEqual(cfg_mod.normalize_quality('1080p'), 'hd')
        self.assertEqual(cfg_mod.normalize_quality('720p'), 'preview')
        self.assertEqual(cfg_mod.normalize_quality('2160p'), '4k')
        with self.assertRaises(ValueError):
            cfg_mod.normalize_quality('invalid-res')

        with tempfile.TemporaryDirectory() as tmp:
            res = cfg_mod.save_execution_config(render_engine='fast_canvas', mode='local_cpu', project_dir=Path(tmp))
            self.assertTrue(res['ok'])
            self.assertEqual(res['scope'], 'project')
            self.assertEqual(res['requestedEngine'], 'fast_canvas')
            self.assertEqual(res['activeEngine'], 'fast_canvas')
            self.assertEqual(res['activeMode'], 'local_cpu')
            self.assertTrue(Path(res['configPath']).is_file())
            with self.assertRaises(ValueError):
                cfg_mod.save_execution_config(render_engine='bogus_engine', project_dir=Path(tmp))

    def test_universal_hindi_markdown_and_arbitrary_devanagari_names(self):
        from agents.story_analysis import analyze_story_to_screenplay

        story = (
            "# **रहस्य**\n"
            "**शैली:** हॉरर\n"
            "## **मुख्य किरदार**\n"
            "- **सविता:** गाँव की महिला।\n"
            "- **बिरजू:** सविता का दोस्त, मेहनती युवक।\n"
            "- **हरिराम:** गाँव का बुजुर्ग।\n"
            "## **सीन 1 — तालाब के पास, रात**\n"
            "**बैकग्राउंड:** कोहरा और चाँदनी।\n"
            "**सविता:** बिरजू, हरिराम ने क्या बताया था?\n"
            "**बिरजू:** मुझे नहीं पता।\n"
            "## **सीन 2 — आखिरी सच**\n"
            "**तांत्रिक:** कौन है वहाँ?\n"
            "## **एनिमेशन के लिए आवश्यक बैकग्राउंड**\n"
            "1. तालाब।\n"
        )
        sp = analyze_story_to_screenplay(story)
        chars = {c['id']: c for c in sp['characters']}
        self.assertIn('savita', chars)
        self.assertIn('biraju', chars)
        self.assertIn('hariram', chars)
        self.assertIn('tantrik', chars)
        self.assertEqual(chars['savita']['gender'], 'female')
        self.assertEqual(chars['biraju']['gender'], 'male')
        self.assertEqual(chars['hariram']['ageGroup'], 'elder')
        self.assertEqual(chars['tantrik']['role'], 'sage')
        self.assertEqual(len(sp['scenes']), 2)
        self.assertEqual(sp['scenes'][0]['locationId'], 'pond-night-fog')
        # Scene 1 cast should not include hariram just because Savita mentioned his name in dialogue
        self.assertEqual(sp['scenes'][0]['cast'], ['savita', 'biraju'])
        # Scene 2 heading has no explicit location keyword -> inherits pond-night-fog
        self.assertEqual(sp['scenes'][1]['locationId'], 'pond-night-fog')


if __name__ == '__main__':
    unittest.main()
