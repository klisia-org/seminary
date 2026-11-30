/**
 * Streaming for uploaded videos, when an installed app provides it (seminary/seminary/video_stream.py).
 *
 * A video first plays as the single file it is in storage. If the site streams lectures, the
 * server answers with an HLS stream signed for this viewer, and the same <video> switches to it:
 * through hls.js, or natively where hls.js cannot run (iOS Safari). The stream may carry
 * some caption languages itself; the caller drops its own <track> for those, so none is listed
 * twice. A site that streams nothing answers once, and no video asks again on this page load.
 */
import { call } from 'frappe-ui'

const HLS_TYPE = 'application/vnd.apple.mpegurl'
let noProvider = false

/** Ask how to play `video`. Resolves to the server's answer, or {status: 'local'}. */
export async function videoPlan(video, { lesson = null, captions = null } = {}) {
	if (noProvider || !video) return { status: 'local' }
	try {
		const plan = await call('seminary.seminary.video_stream.play', {
			video,
			lesson,
			captions: captions ? JSON.stringify(captions) : null,
		})
		if (plan?.status === 'local' && plan.provider === false) noProvider = true
		return plan || { status: 'local' }
	} catch {
		return { status: 'local' }
	}
}

/** Same base language: "pt" matches "pt-BR". */
export const sameLanguage = (a, b) =>
	String(a || '').toLowerCase().replace('_', '-').split('-')[0] ===
	String(b || '').toLowerCase().replace('_', '-').split('-')[0]

/** Switch `el` to the plan's stream, keeping the position. False when it can't. */
export async function attachStream(el, plan) {
	if (!el || plan?.status !== 'ready' || !plan.src) return false
	const at = el.currentTime || 0
	const wasPlaying = !el.paused
	const resume = () => {
		if (at) el.currentTime = at
		if (wasPlaying) el.play().catch(() => {})
	}
	if (plan.poster && !el.getAttribute('poster')) el.setAttribute('poster', plan.poster)
	// hls.js wherever it works; the browser's own HLS only where it doesn't (iOS Safari). Desktop
	// Chrome and Edge now answer "maybe" for HLS and then fail to play it, with no way back.
	const { default: Hls } = await import('hls.js')
	if (!Hls.isSupported()) {
		if (!el.canPlayType(HLS_TYPE)) return false
		el.addEventListener('loadedmetadata', resume, { once: true })
		el.addEventListener(
			'error',
			() => {
				// The stream didn't play: back to the file, which still does.
				el.removeAttribute('src')
				el.load()
			},
			{ once: true },
		)
		el.src = plan.src
		return true
	}
	detachStream(el)
	const hls = new Hls({ renderTextTracksNatively: true })
	el._seminaryHls = hls
	hls.on(Hls.Events.MANIFEST_PARSED, resume)
	hls.on(Hls.Events.ERROR, (_event, data) => {
		// A stream that can't play falls back to the file, which still plays.
		if (data?.fatal) detachStream(el, true)
	})
	hls.loadSource(plan.src)
	hls.attachMedia(el)
	return true
}

export function detachStream(el, reload = false) {
	const hls = el?._seminaryHls
	if (!hls) return
	hls.destroy()
	delete el._seminaryHls
	if (reload) {
		el.removeAttribute('src')
		el.load()
	}
}

/**
 * Stream a plain <video> in place: rich text and older lesson bodies. Its own <track>s for the
 * languages the stream carries are removed.
 */
export async function streamElement(el, options = {}) {
	if (!el || el.dataset.streamAsked) return
	el.dataset.streamAsked = '1'
	const video = options.video || el.getAttribute('src') || el.querySelector('source')?.getAttribute('src')
	const plan = await videoPlan(video, options)
	if (plan.status !== 'ready') return
	el.querySelectorAll('track').forEach((t) => {
		if ((plan.languages || []).some((l) => sameLanguage(l, t.getAttribute('srclang')))) t.remove()
	})
	await attachStream(el, plan)
}

/** A download for offline study: a link valid for minutes, or that it is being prepared. */
export async function requestDownload(video, kind, lesson = null) {
	return call('seminary.seminary.video_stream.download', { video, kind, lesson })
}
