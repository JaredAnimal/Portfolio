import { dartRobotLinks } from './projectDetails'
import type { ProjectLink, ProjectMetric } from './projectDetails'

export type ProjectKind = 'pinchable' | 'hand-tracker' | 'pilight' | 'line-follower' | 'sunflower' | 'wind-turbine'
export type ProjectCategory = 'computer-vision'

export interface Project {
  id: ProjectKind
  /** Grouped projects get their own submenu and directory section instead of the main project list. */
  category?: ProjectCategory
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
    id: 'pinchable',
    category: 'computer-vision',
    number: '06',
    title: 'Pinchable',
    featured: false,
    eyebrow: 'Computer vision',
    subtitle: 'Pinch, pull, and stretch an image into your video call.',
    summary: 'A webcam effect for video calls: pinch with both hands and pull them apart to stretch an image between your fingers, then send the result to Zoom through a virtual camera.',
    tags: ['Python', 'OpenCV', 'MediaPipe', 'pyvirtualcam', 'Zoom'],
    status: 'Prototype',
    metrics: [
      { caption: 'Hands tracked', value: '2' },
      { caption: 'Video output', value: '720p · 30 fps' },
      { caption: 'Aspect snap', value: 'Within 40%' },
    ],
    links: [{ label: 'Source code', source: 'pinchable' }],
    overview: 'Pinchable turns a two-handed pinch into a picture you can hold. Pinch with both hands, bring the pinches together, and pull them apart: a rectangle appears with your fingers at opposite corners, filled with an image you choose or a plain green square. Stretch it, let go to leave it in place, pinch again to grab it, or squeeze it small to make it disappear. The finished video goes to OBS Virtual Camera, so it can be picked as a camera in Zoom.',
    contributions: [
      { title: 'Finding the pinches', text: 'MediaPipe’s hand landmarker tracks up to two hands in each webcam frame. A pinch is the thumb-to-index distance divided by hand size, so it works at any distance from the camera. Two thresholds, on below 0.25 and off above 0.40, keep it from flickering, and the pinch point is the midpoint between the thumb and index fingertips.' },
      { title: 'Arm, stretch, and place', text: 'A small state machine runs the rectangle. Starting both pinches within 80 pixels arms it, pulling past a 130-pixel diagonal makes it appear with the pinches as opposite corners, and letting go leaves it in place. Pinching both hands again grabs it, and squeezing it below 85 pixels removes it.' },
      { title: 'Snapping to shape', text: 'While stretching, width and height follow your hands separately, so the image can distort. When the shape comes within 40% of the image’s own aspect ratio, it locks to that ratio with the same area and center, and it unlocks once pulled more than 50% away. Smoothing on the center and size keeps the corners steady on your fingers.' },
      { title: 'Filling the rectangle', text: 'The chosen image is resized to the rectangle, clipped at the edges of the frame, and pasted into the video. PNG transparency is blended over the camera feed, so a logo can float in the air between your hands. With no image selected, it draws a solid green square.' },
      { title: 'Into the video call', text: 'Each finished frame is sent to OBS Virtual Camera with pyvirtualcam, so Zoom sees it as a regular webcam. The call gets a clean picture without debug overlays, and it is sent unmirrored because Zoom mirrors your self-view on its own.' },
      { title: 'Choosing the image', text: 'A small web page that only listens on the local computer lets you click an image to use it, or drag new images in. The images folder is the source of truth, the choice is saved between runs, and the n and p keys cycle through images from the preview window.' },
    ],
  },
  {
    id: 'hand-tracker',
    category: 'computer-vision',
    number: '05',
    title: 'Hand Tracker',
    featured: false,
    eyebrow: 'Computer vision',
    subtitle: 'The earth in the palm of your hands.',
    summary: 'A computer vision program that puts the earth in the palm of your hands: a webcam tracks both hands, and gestures move, resize, and spin a 3D globe.',
    tags: ['Python', 'OpenCV', 'MediaPipe', 'NumPy', 'Computer vision'],
    status: 'Prototype',
    metrics: [
      { caption: 'Hands tracked', value: '2' },
      { caption: 'Landmarks per hand', value: '21' },
      { caption: 'Top spin speed', value: '1,000°/s' },
    ],
    links: [{ label: 'Source code', source: 'hand-tracker' }],
    overview: 'Hand Tracker puts the earth in the palm of your hands. A webcam feed is mirrored like a selfie camera, MediaPipe finds both hands, and a 3D earth is drawn on top of the video. Close your right hand into a fist to grab the globe and drag it, pinch with both hands and pull apart to resize it, and tilt your open left hand to spin it. Everything runs live in Python with OpenCV, MediaPipe, and NumPy, with no game engine or 3D library.',
    contributions: [
      { title: 'Finding the hands', text: 'A background thread reads the webcam so the main loop never waits on the camera. Each frame is flipped, shrunk to 640 pixels wide, and passed to MediaPipe’s hand landmarker in video mode, which returns 21 landmarks for up to two hands. The program relabels left and right for the mirrored view and falls back to screen position if both hands get the same label.' },
      { title: 'Reading the gestures', text: 'Each hand is reduced to a few numbers. The palm center is the average of five base points. Pinch is the thumb-to-index distance divided by hand size, so it works near or far from the camera. Roll is the angle from the wrist to the middle knuckle, and a fist is when at least three fingertips are closer to the wrist than their middle joints.' },
      { title: 'Gestures to controls', text: 'A right fist drags the earth, keeping the offset from where it was grabbed so it never snaps to your palm. Pinching both hands resizes it relative to the spread at the start of the pinch. Tilting the open left hand past a 10° dead zone sets the spin speed, an upright hand brakes, and lowering the hand lets the earth coast down like a fling. Holding both fists for three seconds resets everything.' },
      { title: 'Drawing a 3D earth', text: 'The globe is rendered from a flat world map without a 3D engine. Every pixel inside the circle is mapped once to a point on a sphere. Each frame, those points are rotated by the spin and a fixed 15° tilt, converted to latitude and longitude, and looked up in the map with OpenCV’s remap. Precomputed lighting, a blue atmosphere at the edge, and a soft alpha mask blend it into the video.' },
      { title: 'Smooth and steady', text: 'Hand positions, pinch, and roll pass through per-hand smoothing filters so jitter doesn’t shake the globe. Pinch uses two thresholds, on below 0.25 and off above 0.40, so it doesn’t flicker at the edge, and a fist never counts as a pinch.' },
      { title: 'Frame-rate independent', text: 'All motion is scaled by the time since the last frame, so the earth moves the same at 15 or 30 frames per second. Speeds ease toward their targets exponentially, and a long hiccup is capped so the earth never teleports.' },
    ],
  },
  {
    id: 'pilight',
    number: '01',
    title: 'Music Matrix',
    featured: false,
    eyebrow: 'Embedded signal processing',
    subtitle: 'Audio-reactive lighting on an ESP32 LED matrix.',
    summary: 'An ESP32 reactive lighting system that turns live audio into eight mirrored rainbow frequency bands on a 64 × 64 LED matrix.',
    tags: ['ESP32', 'Arduino IDE', 'C++', 'Python', 'FFT'],
    status: 'Completed',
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
    summary: 'An ESP32 car that uses eight brightness sensors and PID control firmware to follow a line.',
    tags: ['ESP32', 'Arduino IDE', 'PID control'],
    status: 'Completed',
    metrics: [{ caption: 'Tracking error', value: '4%' }, { caption: 'Control loop period', value: '17 ms' }],
    links: [{ label: 'Source code' }],
    overview: 'I designed an ESP32-based line-following car that uses eight brightness sensors to detect a line. The project brings sensing and control together, with firmware written in the Arduino IDE that implements PID control using sensor feedback.',
    contributions: [
      { title: 'Line detection', text: 'Designed the car around eight brightness sensors to detect the line.' },
      { title: 'Embedded firmware', text: 'Developed ESP32 firmware in the Arduino IDE.' },
      { title: 'Feedback control', text: 'Implemented PID control that steers the car using sensor feedback.' },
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

export const projectCategories: Record<ProjectCategory, { title: string; description: string; tags: string[] }> = {
  'computer-vision': {
    title: 'Computer vision',
    description: 'Webcam projects that track hands in real time and turn gestures into controls.',
    tags: ['Python', 'OpenCV', 'MediaPipe'],
  },
}
export const engineeringProjects = projects.filter(project => !project.category)
export const computerVisionProjects = projects.filter(project => project.category === 'computer-vision')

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

