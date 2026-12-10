import { dartRobotLinks } from './projectDetails'
import type { ProjectLink, ProjectMetric } from './projectDetails'

export type ProjectKind = 'pilight' | 'line-follower' | 'sunflower' | 'wind-turbine'

export interface Project {
  id: ProjectKind
  number: string
  title: string
  featured: boolean
  eyebrow: string
  subtitle: string
  summary: string
  tags: string[]
  status: string
  overview: string
  contributions: { title: string; text: string }[]
  metrics: ProjectMetric[]
  links: ProjectLink[]
}

export const projects: Project[] = [
  {
    id: 'pilight',
    number: '01',
    title: 'Music Matrix',
    featured: false,
    eyebrow: 'Embedded signal processing',
    subtitle: 'Audio-reactive lighting on an ESP32 LED matrix.',
    summary: 'An ESP32 reactive lighting system that turns live audio into eight mirrored rainbow frequency bands on a 64 × 64 LED matrix.',
    tags: ['ESP32', 'Arduino IDE', 'C++', 'Python', 'FFT'],
    status: 'In development',
    metrics: [
      { caption: 'Response latency', value: '<50 ms' },
      { caption: 'Frequency resolution', value: '<2.5 Hz' },
      { caption: 'LED matrix', value: '64 × 64' },
      { caption: 'FFT size', value: '1,024 samples' },
    ],
    links: [{ label: 'Source code', source: 'music-matrix' }, { label: 'Demo videos', href: 'https://github.com/JaredAnimal/Portfolio/releases/tag/FFT' }],
    overview: 'Music Matrix is an ESP32-based reactive LED lighting system that turns live audio into an animated frequency display. The project combines Python FFT work with Arduino/C++ firmware that handles audio capture, analysis, and rendering directly on the ESP32. Its 64 × 64 HUB75 panel displays eight mirrored rainbow frequency bands, peak markers, and musical pitch references.',
    contributions: [
      { title: 'From sound to spectrum', text: 'Use FFT analysis to extract frequency information from audio. The Arduino sketch samples a MAX9814 analog microphone at a requested 32 kHz, removes the measured DC bias, applies a Hann window, and groups a 1,024-point FFT into eight logarithmically spaced bands.' },
      { title: 'Embedded reactive lighting', text: 'Run audio capture and FFT processing on one ESP32 core while the other draws the latest spectrum. Double-buffered panel output, fast rise, slower decay, and held peak markers translate changing audio into light without a computer processing the audio.' },
      { title: 'Tuning and testing', text: 'Use bench testing to tune the audio response and display. A noise gate and cubic response curve suppress quiet input, while mirrored rainbow bars retain white caps at rest. Note labels reference band centers rather than detecting individual notes.' },
    ],
  },
  {
    id: 'line-follower',
    number: '02',
    title: 'PID Line-Following Car',
    featured: false,
    eyebrow: 'Feedback control',
    subtitle: 'An ESP32 car with eight-sensor line tracking.',
    summary: 'An ESP32 car in progress, using eight brightness sensors and firmware designed to implement PID line-following control.',
    tags: ['ESP32', 'Arduino IDE', 'PID control'],
    status: 'In progress',
    metrics: [{ caption: 'Tracking error', value: '4%' }, { caption: 'Control loop period', value: '17 ms' }],
    links: [{ label: 'Source code' }],
    overview: 'I’m designing an ESP32-based line-following car that uses eight brightness sensors to detect a line. The project brings sensing and control together, with firmware in development in the Arduino IDE to implement PID control using sensor feedback.',
    contributions: [
      { title: 'Line detection', text: 'Designing the car around eight brightness sensors to detect the line.' },
      { title: 'Embedded firmware', text: 'Developing ESP32 firmware in the Arduino IDE.' },
      { title: 'Feedback control', text: 'Implementing PID control using sensor feedback as part of the ongoing firmware development.' },
    ],
  },
  {
    id: 'sunflower',
    number: '03',
    title: 'USS Sunflower',
    featured: false,
    eyebrow: 'Underwater robotics',
    subtitle: 'A team-built underwater robot with six motors.',
    summary: 'An underwater robotics team project, bringing a cylindrical body, motor layout, and custom mounting design together.',
    tags: ['Underwater robotics', 'CAD', 'Mechanical design'],
    status: 'Course project',
    overview: 'USS Sunflower is the underwater robot I developed with my team for our underwater robotics course. Our design snapshot explores a cylindrical body with internal wiring, a six-motor layout, and custom motor mounts. It also documents plans for controller input, 3D-printed parts, and a shark-fin detail.',
    contributions: [
      { title: 'Movement underwater', text: 'The team’s CAD layout places two motors centrally for vertical movement, with four front and rear motors for horizontal movement and yaw control.' },
      { title: 'Body and motor mounts', text: 'Custom split clamps and supporting brackets attach the motors to the cylindrical body, with openings to route wiring inside.' },
      { title: 'Control and fabrication', text: 'The design explores PS4 controller input, 3D-printed parts, and a shark fin with segmented laser engraving around the body.' },
    ],
    metrics: [{ caption: 'Dive depth', value: '33 ft' }, { caption: 'Underwater runtime', value: '30 min' }],
    links: [],
  },
  {
    id: 'wind-turbine',
    number: '04',
    title: 'Wind turbine',
    featured: true,
    eyebrow: 'Energy systems',
    subtitle: 'Building and testing four turbine designs.',
    summary: 'A team wind-turbine project comparing Savonius, horizontal-axis, vertical-axis, and bladeless designs.',
    tags: ['Savonius', 'HAWT', 'VAWT', 'Bladeless'],
    status: 'Tested',
    overview: 'We built a wind turbine and tested four designs: Savonius, horizontal-axis (HAWT), vertical-axis (VAWT), and bladeless. The project explored how different turbine designs respond to wind.',
    contributions: [
      { title: 'Four designs', text: 'Tested Savonius, horizontal-axis, vertical-axis, and bladeless configurations.' },
      { title: 'Building and testing', text: 'Worked as a team to build the turbine and compare the designs through testing.' },
    ],
    metrics: [{ caption: 'Output voltage', value: '17 V' }, { caption: 'Max RPM', value: '82' }],
    links: [],
  },
]

// The homepage selection is independent of the complete project directory.
export const featuredProjects = [
  {
    id: 'dart-robot' as const,
    title: 'Dart-launching robot',
    eyebrow: 'Robotics',
    summary: 'A robotic dart launcher featured in the district innovation showcase.',
    tags: ['Robotics', 'Mechanical design'],
    status: 'Robotics project',
    metrics: [],
    links: dartRobotLinks,
  },
  ...projects.filter(project => project.featured),
]

