import { useEffect, useRef, useState } from 'react'
import { brightLightMainPhoto } from '../photos'
import { musicMatrixVideos } from '../videos'
import './VideoSlideshow.css'

function Chevron({ back = false }: { back?: boolean }) {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true"><path d={back ? 'm14 6-6 6 6 6' : 'm10 6 6 6-6 6'} /></svg>
}

export default function VideoSlideshow() {
  const [index, setIndex] = useState(0)
  const [started, setStarted] = useState(false)
  const [failed, setFailed] = useState(false)
  const videoRef = useRef<HTMLVideoElement>(null)
  const touchStart = useRef<{ x: number; y: number } | null>(null)
  const clip = musicMatrixVideos[index]

  useEffect(() => {
    const video = videoRef.current
    return () => {
      video?.pause()
      video?.removeAttribute('src')
      video?.load()
    }
  }, [index])

  function select(next: number) {
    const target = (next + musicMatrixVideos.length) % musicMatrixVideos.length
    if (target === index) return
    const video = videoRef.current
    const playing = !!video && !video.paused && !video.ended
    video?.pause()
    setStarted(playing)
    setFailed(false)
    setIndex(target)
  }

  return <section className="video-slideshow" aria-label="Music Matrix demonstrations" aria-roledescription="carousel"
    onKeyDown={event => {
      // Leave the native player's seeking and volume shortcuts alone.
      if ((event.target as HTMLElement).closest('video') || event.altKey || event.ctrlKey || event.metaKey) return
      if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
        event.preventDefault()
        select(index + (event.key === 'ArrowRight' ? 1 : -1))
      }
    }}>
    <div className="video-slideshow__heading">
      <div><p className="project-page-kicker">IN MOTION</p><h2>Music Matrix in action</h2></div>
      <span className="video-slideshow__total">5 demonstrations</span>
    </div>
    <div className="video-slideshow__stage" role="group" aria-roledescription="slide" aria-label={`${index + 1} of 5: ${clip.label}`}
      onTouchStart={event => {
        const touch = event.touches[0]
        touchStart.current = event.touches.length === 1 ? { x: touch.clientX, y: touch.clientY } : null
      }}
      onTouchEnd={event => {
        const start = touchStart.current
        touchStart.current = null
        // Swiping is available on the preview; playback keeps native touch controls.
        if (!start || started) return
        const dx = event.changedTouches[0].clientX - start.x
        const dy = event.changedTouches[0].clientY - start.y
        if (Math.abs(dx) > 55 && Math.abs(dx) > Math.abs(dy) * 1.5) select(index + (dx < 0 ? 1 : -1))
      }} onTouchCancel={() => { touchStart.current = null }}>
      <video key={clip.id} ref={videoRef} className="video-slideshow__video"
        src={started ? clip.src : undefined} poster={brightLightMainPhoto.src}
        width="3840" height="2160" controls={started && !failed} playsInline preload="none"
        autoPlay={started} aria-label={`${clip.label} — Music Matrix FFT demonstration`}
        onError={() => setFailed(true)} />
      {!started && <button type="button" className="video-slideshow__play" aria-label={`Play ${clip.label}`} onClick={() => setStarted(true)}>
        <span className="video-slideshow__play-icon"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M9 5v14l11-7z" /></svg></span>
        <span>Watch demonstration</span>
      </button>}
      {failed && <div className="video-slideshow__error" role="status"><p>This video couldn’t play in your browser.</p><a href={clip.src} target="_blank" rel="noreferrer">Open {clip.label}</a><button type="button" onClick={() => { setFailed(false); videoRef.current?.load(); void videoRef.current?.play().catch(() => {}) }}>Try again</button></div>}
    </div>
    <div className="video-slideshow__footer">
      <p className="video-slideshow__caption" aria-live="polite" aria-atomic="true"><span>{clip.label}</span><span>{String(index + 1).padStart(2, '0')} / 05</span></p>
      <div className="video-slideshow__navigation" role="group" aria-label="Choose a demonstration">
        <button type="button" className="video-slideshow__arrow" aria-label="Previous video" onClick={() => select(index - 1)}><Chevron back /></button>
        <div className="video-slideshow__choices">{musicMatrixVideos.map((item, position) => <button type="button" key={item.id}
          aria-label={`Show ${item.label}`} aria-pressed={position === index} onClick={() => select(position)}><span>{String(item.id).padStart(2, '0')}</span></button>)}</div>
        <button type="button" className="video-slideshow__arrow" aria-label="Next video" onClick={() => select(index + 1)}><Chevron /></button>
      </div>
      <a className="video-slideshow__original" href={clip.src} target="_blank" rel="noreferrer">Open original <span aria-hidden="true">↗</span></a>
    </div>
  </section>
}
