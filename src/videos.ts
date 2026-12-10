import assembly from './assets/videos/wind-turbine/h-rotor-assembly.mp4'
import assemblyPoster from './assets/videos/wind-turbine/h-rotor-assembly.jpg'
import prototype from './assets/videos/wind-turbine/h-rotor-prototype.mp4'
import prototypePoster from './assets/videos/wind-turbine/h-rotor-prototype.jpg'
import test from './assets/videos/wind-turbine/wind-tunnel-test.mp4'
import testPoster from './assets/videos/wind-turbine/wind-tunnel-test.jpg'
import voltage from './assets/videos/wind-turbine/voltage-measurement.mp4'
import voltagePoster from './assets/videos/wind-turbine/voltage-measurement.jpg'
import trackRun from './assets/videos/line-follower/track-run.mp4'
import trackRunPoster from './assets/videos/line-follower/track-run.jpg'
import fftPoster4 from './assets/videos/music-matrix/video-4.jpg'
import fftPoster5 from './assets/videos/music-matrix/video-5.jpg'
import fftPoster3 from './assets/videos/music-matrix/video-3.jpg'
import fftPoster2 from './assets/videos/music-matrix/video-2.jpg'
import fftPoster1 from './assets/videos/music-matrix/video-1.jpg'

import trackRun2 from './assets/videos/line-follower/track-run-2.mp4'
import trackRun2Poster from './assets/videos/line-follower/track-run-2.jpg'

export interface ProjectVideoAsset {
  src: string
  poster: string
  caption: string
  originalUrl?: string
}

// Original 3840 × 2160 H.264/AAC clips stay on the release, outside the site bundle.
// Release file names keep their original numbers; visitors see the clips numbered 1–5 in play order.
export const musicMatrixVideos = [4, 5, 3, 2, 1].map((id, index) => ({
  id,
  label: `Video ${index + 1}`,
  poster: [fftPoster4, fftPoster5, fftPoster3, fftPoster2, fftPoster1][index],
  src: `https://github.com/JaredAnimal/Portfolio/releases/download/FFT/Video${id}.MOV`,
}))

export const pidCarVideo: ProjectVideoAsset = {
  src: trackRun,
  poster: trackRunPoster,
  caption: 'PID car following the marked course',
  originalUrl: 'https://github.com/JaredAnimal/Portfolio/releases/download/PIDCar/IMG_4535.1.MOV',
}

export const latestPidCarVideo: ProjectVideoAsset = {
  src: trackRun2,
  poster: trackRun2Poster,
  caption: 'PID car — latest track run',
  originalUrl: 'https://github.com/JaredAnimal/Portfolio/releases/download/PIDCAr2/IMG_4725.MOV',
}

export const windTurbineVideos: ProjectVideoAsset[] = [
  { src: assembly, poster: assemblyPoster, caption: 'H-rotor assembly animation' },
  { src: prototype, poster: prototypePoster, caption: 'Wind turbine H-rotor prototype' },
  { src: test, poster: testPoster, caption: 'Wind turbine airflow test' },
  { src: voltage, poster: voltagePoster, caption: 'Wind turbine voltage measurement' },
]

