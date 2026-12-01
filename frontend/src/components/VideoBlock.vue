<template>
	<div class="video-block">
		<!-- The controls sit on the video itself, not on the block, which also holds the downloads. -->
		<div ref="videoContainer" class="group relative">
		<!-- eslint-disable-next-line vuejs-accessibility/click-events-have-key-events, vuejs-accessibility/no-static-element-interactions -- a click on the video is a mouse shortcut for the Play button below, which the keyboard reaches -->
		<video
			@timeupdate="updateTime"
			@ended="videoEnded"
			@click="togglePlay"
			oncontextmenu="return false"
			class="rounded-lg border border-outline-gray-1 group cursor-pointer"
			ref="videoRef"
		>
			<source :src="fileURL" :type="type" />
			<!-- The lesson's caption files (102 §6). Only videos Seminary plays itself
			     get these; YouTube and Vimeo embeds keep their own captions. A stream that
			     carries a language itself replaces that file's track. -->
			<track
				v-for="track in localCaptions"
				:key="track.file"
				kind="captions"
				:srclang="track.language"
				:label="track.label"
				:src="track.file"
			/>
		</video>
		<div
			class="flex items-center space-x-2 bg-surface-gray-3 rounded-md p-0.5 absolute bottom-3 w-[98%] left-0 right-0 mx-auto opacity-0 group-hover:opacity-100 group-focus-within:opacity-100"
		>
			<!-- The click is on the button, not its icon, so Enter and Space work (102 §9). -->
			<Button :aria-label="playing ? __('Pause') : __('Play')" variant="ghost" @click="playing ? pauseVideo() : playVideo()">
				<template #icon>
					<Play
						v-if="!playing"
						class="w-4 h-4 text-ink-gray-9"
					/>
					<Pause v-else class="w-4 h-4 text-ink-gray-9" />
				</template>
			</Button>
			<Button :aria-label="muted ? __('Unmute') : __('Mute')" variant="ghost" @click="toggleMute">
				<template #icon>
					<Volume2 v-if="!muted" class="w-4 h-4 text-ink-gray-9" />
					<VolumeX v-else class="w-4 h-4 text-ink-gray-9" />
				</template>
			</Button>
			<input
				type="range"
				:aria-label="__('Position')"
				min="0"
				:max="duration"
				step="0.1"
				v-model="currentTime"
				@input="changeCurrentTime"
				class="duration-slider w-full h-1"
			/>
			<span class="text-xs font-medium">
				{{ formatTime(currentTime) }} / {{ formatTime(duration) }}
			</span>
			<select
				v-if="trackList.length"
				v-model="activeTrack"
				:aria-label="__('Captions')"
				class="h-7 rounded border-none bg-transparent py-0 pl-1 pr-6 text-xs text-ink-gray-9 focus:ring-1 focus:ring-outline-gray-3"
				@change="chooseTrack"
			>
				<option :value="-1">{{ __('Captions off') }}</option>
				<option v-for="track in trackList" :key="track.index" :value="track.index">
					{{ track.label }}
				</option>
			</select>
			<Button :aria-label="__('Full screen')" variant="ghost" @click="toggleFullscreen">
				<template #icon>
					<Maximize class="w-4 h-4 text-ink-gray-9" />
				</template>
			</Button>
		</div>
		</div>
		<!-- Offline study where the school and course allow it (a lecture streamed by the site). -->
		<div v-if="downloadKinds.length" class="mt-2 flex flex-wrap items-center gap-2 text-sm text-ink-gray-6">
			<Button v-for="kind in downloadKinds" :key="kind" size="sm" :disabled="preparing(kind)"
				:aria-busy="preparing(kind) ? 'true' : 'false'" @click="download(kind)">
				<template #prefix>
					<Download class="h-4 w-4" aria-hidden="true" />
				</template>
				{{ downloadLabel(kind) }}
			</Button>
			<span role="status">
				{{ downloadKinds.some(preparing)
					? __('The file is being made; this takes a few minutes. You can leave this page.')
					: __('For your own study only.') }}
			</span>
		</div>
	</div>
</template>
<script setup>
import { ref, onMounted, onBeforeUnmount, computed } from 'vue'
import { Download, Play, Pause, Maximize, Volume2, VolumeX } from 'lucide-vue-next'
import { Button } from 'frappe-ui'
import { userLocale } from '@seminary/portal-shell'
import { attachStream, detachStream, requestDownload, sameLanguage, videoPlan } from '@/utils/videoStream'

const videoRef = ref(null)
const videoContainer = ref(null)
let playing = ref(false)
let currentTime = ref(0)
let duration = ref(0)
let muted = ref(false)

const props = defineProps({
	file: {
		type: String,
		required: true,
	},
	type: {
		type: String,
		default: 'video/mp4',
	},
	// [{ language, label, file }] from the lesson (102 §6).
	captions: {
		type: Array,
		default: () => [],
	},
	// The lesson the video plays in: its gate, and its course's download choice.
	lesson: {
		type: String,
		default: null,
	},
})

// How the site plays this video: a stream for this viewer, or the file (video_stream.py).
const plan = ref({ status: 'local' })
const streamed = computed(() => (plan.value.status === 'ready' ? plan.value.languages || [] : []))
const localCaptions = computed(() =>
	props.captions.filter((c) => !streamed.value.some((l) => sameLanguage(l, c.language)))
)

// Every caption track the video has, its own files and the stream's alike, read from the
// element itself so the menu and the tracks never disagree.
const trackList = ref([])
const activeTrack = ref(-1)
let chosen = false

const readTracks = () => {
	const tracks = Array.from(videoRef.value?.textTracks || [])
	trackList.value = tracks
		.map((t, index) => ({ index, label: t.label || t.language, language: t.language, kind: t.kind }))
		.filter((t) => t.kind === 'captions' || t.kind === 'subtitles')
	if (!chosen) activeTrack.value = defaultTrack()
	showTrack()
}

// The track in the viewer's language: the exact tag first, then the same base
// language ("pt" for "pt-BR"). None matching leaves captions off.
const defaultTrack = () => {
	const locale = userLocale().toLowerCase()
	const tags = trackList.value.map((t) => String(t.language || '').toLowerCase().replace('_', '-'))
	const exact = tags.indexOf(locale)
	const index = exact !== -1 ? exact : tags.findIndex((tag) => sameLanguage(tag, locale))
	return index === -1 ? -1 : trackList.value[index].index
}

const showTrack = () => {
	const tracks = videoRef.value?.textTracks || []
	for (let i = 0; i < tracks.length; i++) {
		tracks[i].mode = i === Number(activeTrack.value) ? 'showing' : 'disabled'
	}
}

const chooseTrack = () => {
	chosen = true
	showTrack()
}

// Downloads for offline study (101a §10): offered only where the school and course allow.
const downloads = computed(() => (plan.value.status === 'ready' ? plan.value.downloads || {} : {}))
const downloadState = ref({})
const downloadKinds = computed(() => ['video', 'audio'].filter((k) => k in downloads.value))
const preparing = (kind) =>
	(downloadState.value[kind] || (downloads.value[kind] === 'Preparing' ? 'preparing' : '')) === 'preparing'
const downloadLabel = (kind) => {
	if (preparing(kind)) return __('Preparing…')
	return kind === 'video' ? __('Download video') : __('Download audio')
}
let poll = null

const download = async (kind) => {
	downloadState.value = { ...downloadState.value, [kind]: 'asking' }
	let answer
	try {
		answer = await requestDownload(props.file, kind, props.lesson)
	} catch {
		answer = { status: 'unavailable' }
	}
	downloadState.value = { ...downloadState.value, [kind]: answer.status }
	if (answer.status === 'ready' && answer.url) {
		window.location.assign(answer.url)
	} else if (answer.status === 'preparing' && !poll) {
		// The first download of a lecture is made on request; ask again until it is ready.
		poll = setInterval(async () => {
			const again = await requestDownload(props.file, kind, props.lesson).catch(() => null)
			if (again?.status === 'ready') {
				clearInterval(poll)
				poll = null
				downloadState.value = { ...downloadState.value, [kind]: 'ready' }
			}
		}, 15000)
	}
}

// Not awaited: the file plays meanwhile, and the stream takes over where it reached.
const startStream = async () => {
	if (isYoutube.value || !props.file) return
	const answer = await videoPlan(props.file, { lesson: props.lesson })
	if (answer.status !== 'ready') return
	plan.value = answer
	if (!(await attachStream(videoRef.value, answer))) plan.value = { status: 'local' }
}

onBeforeUnmount(() => {
	if (poll) clearInterval(poll)
	detachStream(videoRef.value)
})

onMounted(() => {
	const tracks = videoRef.value?.textTracks
	if (tracks) {
		tracks.addEventListener('addtrack', readTracks)
		tracks.addEventListener('removetrack', readTracks)
	}
	readTracks()
	startStream()
	setTimeout(() => {
		const trackTime = () => {
			videoRef.value.ontimeupdate = () => {
				currentTime.value = videoRef.value.currentTime
			}
		}
		videoRef.value.onloadedmetadata = () => {
			const reported = videoRef.value.duration
			// WebM clips recorded with MediaRecorder report `Infinity` because the
			// blob ships without duration metadata. Seek past the end once to force
			// the browser to resolve the real duration, then reset to the start.
			if (!isFinite(reported)) {
				videoRef.value.ontimeupdate = () => {
					duration.value = videoRef.value.duration
					videoRef.value.currentTime = 0
					trackTime()
				}
				videoRef.value.currentTime = 1e101
				return
			}
			duration.value = reported
			trackTime()
		}
	}, 0)
})

const isYoutube = computed(() => {
	return props.type == 'video/youtube'
})

const fileURL = computed(() => {
	// `.value`, not the ref: a ref object is always truthy, so this branch used to
	// run for *every* video and append YouTube player parameters to ordinary file
	// URLs. That was invisible while files were served from /private/files/, which
	// ignores a query string — but an offloaded file's URL carries its object key
	// in one, and `…?key=media/ab/<hash>?autoplay=0` resolves to no File row, so
	// the download endpoint refused it as 403 and the player rendered empty.
	if (isYoutube.value) {
		let url = props.file
		if (url.includes('watch?v=')) {
			url = url.replace('watch?v=', 'embed/')
		}
		return `${url}?autoplay=0&controls=0&disablekb=1&playsinline=1&cc_load_policy=1&cc_lang_pref=auto`
	}
	return props.file
})

const playVideo = () => {
	videoRef.value.play()
	playing.value = true
}

const pauseVideo = () => {
	videoRef.value.pause()
	playing.value = false
}

const togglePlay = () => {
	if (playing.value) {
		pauseVideo()
	} else {
		playVideo()
	}
}

const videoEnded = () => {
	playing.value = false
}

const toggleMute = () => {
	videoRef.value.muted = !videoRef.value.muted
	muted.value = videoRef.value.muted
}

const changeCurrentTime = () => {
	videoRef.value.currentTime = currentTime.value
}

const formatTime = (time) => {
	if (!isFinite(time)) return '0:00'
	const minutes = Math.floor(time / 60)
	const seconds = Math.floor(time % 60)
	return `${minutes}:${seconds < 10 ? '0' : ''}${seconds}`
}

const toggleFullscreen = () => {
	if (document.fullscreenElement) {
		document.exitFullscreen()
	} else {
		videoContainer.value.requestFullscreen()
	}
}
</script>

<style scoped>
.video-block {
	width: 100%;
	max-width: 900px;
	margin: 0 auto;
}

.video-block video {
	width: 100%;
	height: auto;
}

iframe {
	width: 100%;
	min-height: 500px;
}

.duration-slider {
	flex: 1;
	-webkit-appearance: none;
	appearance: none;
	background-color: theme('colors.gray.400');
	cursor: pointer;
}

.duration-slider::-webkit-slider-thumb {
	height: 10px;
	width: 10px;
	appearance: none;
	-webkit-appearance: none;
	background-color: theme('colors.gray.900');
}

@media screen and (-webkit-min-device-pixel-ratio: 0) {
	input[type='range'] {
		overflow: hidden;
		width: 150px;
		appearance: none;
		-webkit-appearance: none;
	}

	input[type='range']::-webkit-slider-thumb {
		appearance: none;
		-webkit-appearance: none;
		cursor: pointer;
		box-shadow: -500px 0 0 500px theme('colors.gray.900');
	}
}
</style>
