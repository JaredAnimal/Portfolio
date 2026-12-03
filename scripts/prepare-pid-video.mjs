import { createHash } from 'node:crypto'
import { createReadStream, createWriteStream, existsSync } from 'node:fs'
import { mkdir, rename, rm } from 'node:fs/promises'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { Readable } from 'node:stream'
import { pipeline } from 'node:stream/promises'
import { execFileSync } from 'node:child_process'

const output = 'src/assets/videos/line-follower'
const video = join(output, 'track-run-2.mp4')
const poster = join(output, 'track-run-2.jpg')
if (existsSync(video) && existsSync(poster)) {
  console.log('PID car video is already prepared.')
  process.exit(0)
}

execFileSync('ffmpeg', ['-version'], { stdio: 'ignore' })
const source = join(tmpdir(), 'portfolio-pidcar2-IMG_4725.MOV')
const tempVideo = join(output, 'track-run-2.tmp.mp4')
const tempPoster = join(output, 'track-run-2.tmp.jpg')
await mkdir(output, { recursive: true })
try {
  const response = await fetch('https://github.com/JaredAnimal/Portfolio/releases/download/PIDCAr2/IMG_4725.MOV')
  if (!response.ok || !response.body) throw new Error(`Video download failed: ${response.status}`)
  await pipeline(Readable.fromWeb(response.body), createWriteStream(source))
  const hash = createHash('sha256')
  for await (const chunk of createReadStream(source)) hash.update(chunk)
  if (hash.digest('hex') !== '10a2a808250c3f8639c50f7ea4177d699e16ba4ea5020bca054a04041f04d801') {
    throw new Error('PIDCAr2 release video checksum mismatch')
  }
  const probe = JSON.parse(execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_streams', '-of', 'json', source], { encoding: 'utf8' }))
  const hdr = ['smpte2084', 'arib-std-b67'].includes(probe.streams[0]?.color_transfer)
  const filters = [
    ...(hdr ? ['zscale=t=linear:npl=100', 'format=gbrpf32le', 'tonemap=tonemap=hable', 'zscale=p=bt709:t=bt709:m=bt709:r=tv'] : []),
    'scale=720:1280:force_original_aspect_ratio=decrease:force_divisible_by=2',
    'setsar=1',
    'format=yuv420p',
  ]
  execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'warning', '-y', '-i', source,
    '-map', '0:v:0', '-map', '0:a:0?', '-vf', filters.join(','), '-r', '30',
    '-c:v', 'libx264', '-preset', 'fast', '-crf', '23', '-c:a', 'aac', '-b:a', '128k',
    '-movflags', '+faststart', '-map_metadata', '-1', tempVideo], { stdio: 'inherit' })
  execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', tempVideo,
    '-frames:v', '1', '-q:v', '3', '-update', '1', tempPoster], { stdio: 'inherit' })
  await rename(tempVideo, video)
  await rename(tempPoster, poster)
  console.log('Prepared browser-compatible PID car video and poster.')
} finally {
  await Promise.all([source, tempVideo, tempPoster].map(path => rm(path, { force: true })))
}
