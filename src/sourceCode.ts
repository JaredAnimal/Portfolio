import picklebotSource from './assets/source/picklebot.js?raw'
import musicMatrixSource from './assets/source/music-matrix/MusicMatrix.ino?raw'
import spectrumUiSource from './assets/source/music-matrix/SpectrumUi.h?raw'
import handTrackerMain from './assets/source/hand-tracker/main.py?raw'
import handTrackerTracking from './assets/source/hand-tracker/HandEarth.py?raw'
import handTrackerControls from './assets/source/hand-tracker/controls.py?raw'
import handTrackerEarth from './assets/source/hand-tracker/Earth.py?raw'
import pinchableMain from './assets/source/pinchable/pinchable.py?raw'
import pinchablePicker from './assets/source/pinchable/image_picker.py?raw'

export type SourceCodeId = 'picklebot' | 'music-matrix' | 'hand-tracker' | 'pinchable'

export const sourceProjects = {
  picklebot: {
    title: 'Picklebot',
    files: [{ name: 'picklebot.js', language: 'JavaScript', icon: 'JS', content: picklebotSource }],
  },
  'music-matrix': {
    title: 'Music Matrix',
    files: [
      { name: 'MusicMatrix.ino', language: 'Arduino / C++', icon: 'C++', content: musicMatrixSource },
      { name: 'SpectrumUi.h', language: 'C++ header', icon: 'C++', content: spectrumUiSource },
    ],
  },
  'hand-tracker': {
    title: 'Hand Tracker',
    files: [
      { name: 'main.py', language: 'Python', icon: 'PY', content: handTrackerMain },
      { name: 'HandEarth.py', language: 'Python', icon: 'PY', content: handTrackerTracking },
      { name: 'controls.py', language: 'Python', icon: 'PY', content: handTrackerControls },
      { name: 'Earth.py', language: 'Python', icon: 'PY', content: handTrackerEarth },
    ],
  },
  pinchable: {
    title: 'Pinchable',
    files: [
      { name: 'pinchable.py', language: 'Python', icon: 'PY', content: pinchableMain },
      { name: 'image_picker.py', language: 'Python', icon: 'PY', content: pinchablePicker },
    ],
  },
} satisfies Record<SourceCodeId, { title: string; files: { name: string; language: string; icon: string; content: string }[] }>
