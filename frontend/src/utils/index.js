import { toast, createResource } from 'frappe-ui'
import { Quiz } from '@/utils/quiz'
import { Assignment } from '@/utils/assignment'
import { Exam} from '@/utils/exam'
import { SelfAssessment, DevelopmentPlan } from '@/utils/reflection'
import { DiscussionActivity } from '@/utils/discussionactivity'
import { OralActivity } from '@/utils/oralactivity'
import { FeedbackActivity } from '@/utils/feedbackactivity'
import { Upload } from '@/utils/upload'
import { Markdown } from '@/utils/markdownParser'
import Header from '@editorjs/header'
import Paragraph from '@editorjs/paragraph'
import { CodeBox } from '@/utils/code'
// The highlight.js theme, bundled from the package the app already
// depends on rather than fetched from a mutable jsDelivr tag ref on
// every lesson view (p010 H12, p005a A03-3).
import 'highlight.js/styles/atom-one-dark.css'
import NestedList from '@editorjs/nested-list'
import InlineCode from '@editorjs/inline-code'
import { watch } from 'vue'
import dayjs from '@/utils/dayjs'
import Embed from '@editorjs/embed'
import { AltImage } from '@/utils/altimage'
import Table from '@editorjs/table'
import { FolderTool } from '@/utils/foldertool'
import { IframeEmbed } from '@/utils/iframetool'
import { VideoRecord } from '@/utils/videorecord'
import { userLocale } from '@seminary/portal-shell'

export function createToast(options = {}) {
	// frappe-ui's `toast` is an object (toast.create/success/error/…), not a
	// callable. Map the app's historical {title, text, icon, timeout} shape onto
	// toast.create({message, type, duration}).
	const { title, message, text, icon, type, timeout, duration } = options
	let toastType = type
	if (!toastType) {
		if (icon === 'check') toastType = 'success'
		else if (icon === 'alert-circle') toastType = 'warning'
		else toastType = 'info'
	}
	toast.create({
		message: message || title || text || '',
		type: toastType,
		duration: duration ?? timeout ?? 5,
	})
}

// dayjs rather than VueUse's useTimeAgo, whose wording is English-only; dayjs carries the
// user's locale (decision 071).
// A server datetime ("2026-11-21 14:05:00") is naive in the site's zone, not
// the browser's; parse it there so a viewer elsewhere sees their own time.
// Values that carry a zone (ISO with Z or an offset) and Date objects pass
// through unchanged.
const NAIVE = /^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2}(\.\d+)?)?$/
export function siteDate(value) {
	const zone = typeof window !== 'undefined' ? window.site_time_zone : null
	if (zone && typeof value === 'string' && NAIVE.test(value.trim())) {
		try {
			return dayjs.tz(value.trim().replace('T', ' '), zone)
		} catch {
			/* unknown zone: fall back to the browser's reading */
		}
	}
	return dayjs(value)
}

export function timeAgo(date) {
	return date ? siteDate(date).fromNow() : ''
}

export function formatTime(timeString) {
	if (!timeString) return ''
	const [hour, minute] = timeString.split(':').map(Number)

	// Create a Date object with dummy values for day, month, and year
	const dummyDate = new Date(0, 0, 0, hour, minute)

	// The user's language picks the clock: 12-hour in English, 24-hour in es/pt (decision 071).
	const formattedTime = new Intl.DateTimeFormat(userLocale(), {
		hour: 'numeric',
		minute: 'numeric',
	}).format(dummyDate)

	return formattedTime
}

// Credits are fractional (decisions/123): 3 shows as 3, 1.5 as 1.5, in the
// reader's locale.
export function formatCredits(value) {
	const rounded = Math.round((Number(value) || 0) * 100) / 100
	return rounded.toLocaleString(userLocale(), { maximumFractionDigits: 2 })
}

export function formatNumber(number) {
	return number.toLocaleString(userLocale(), {
		maximumFractionDigits: 0,
	})
}

// Shared upload size limit, fetched once. Components read `uploadLimits.data`
// (`{ max_upload_bytes, max_upload_mb, max_recording_mb }`) and validate against
// it with `validateFileSize` before handing a file to the uploader.
//
// Not `auto`: this runs when the module is first imported, which is before
// main.js calls setConfig('resourceFetcher', frappeRequest). An auto resource
// then goes through frappe-ui's default fetcher, which requests the bare method
// name as a relative URL, gets the portal HTML back, and leaves `data` empty.
// main.js fetches it once the fetcher is configured.
export const uploadLimits = createResource({
	url: 'seminary.seminary.lesson_media.get_upload_limits',
	cache: ['uploadLimits'],
})

/**
 * Whether a file will be uploaded straight to object storage.
 *
 * This has to mirror the server's routing rule exactly, because it decides which
 * ceiling applies — the large direct one or the much smaller worker one. Rather
 * than restate the rule here, `get_upload_limits()` publishes it from the same
 * constants the server routes on (`seminary/storage/routing.py`).
 */
function goesDirect(file) {
	const rule = uploadLimits.data?.direct_rule
	if (!rule) return false

	const extension = '.' + (file.name.split('.').pop() || '').toLowerCase()
	if (rule.never_offload_extensions?.includes(extension)) return false
	if (file.size < rule.min_bytes) return false
	if (rule.offload_extensions?.includes(extension)) return true
	return Boolean(rule.offload_unknown_types)
}

/**
 * The size this particular file may be, in bytes.
 *
 * A direct upload escapes both Frappe's `max_file_size` and nginx's request-body
 * cap, so its ceiling is far higher. Anything still going through a worker is
 * bound by the worker limit — applying the direct ceiling to those would wave a
 * file through here only for the server to refuse it after the user waited for
 * the upload.
 */
export function effectiveUploadBytes(file) {
	const direct = uploadLimits.data?.max_direct_upload_bytes
	if (file && direct && goesDirect(file)) return direct
	return uploadLimits.data?.max_upload_bytes || direct || 0
}

/** The headline figure for a "Max N MB" hint, which has no particular file. */
export function effectiveUploadMb() {
	const bytes =
		uploadLimits.data?.max_direct_upload_bytes || uploadLimits.data?.max_upload_bytes || 0
	return bytes ? Math.round(bytes / (1024 * 1024)) : null
}

/**
 * Returns an error string when `file` exceeds the allowed upload size, or
 * undefined when it is fine — matching frappe-ui FileUploader's `validateFile`
 * contract (a returned string blocks the upload and is shown to the user).
 *
 * Catching this here is what makes the limit legible: the server does enforce it,
 * but its refusal surfaces through the uploader as a bare "Error Uploading File",
 * which tells the user nothing they can act on.
 */
export function validateFileSize(file, { allowDirect = false } = {}) {
	// Defaults to the worker ceiling, and every caller that has *not* adopted the
	// direct path must keep that default. The direct ceiling is ~80x larger, so
	// applying it to a worker upload waves a file through here and then loses it
	// to a 413 — a bare werkzeug page with no message, after the user has already
	// waited out the whole transfer. Opting in is the safe direction: a new call
	// site that forgets gets a limit that is too strict, not one that lies.
	//
	// `allowDirect: true` belongs only where the upload really goes to object
	// storage — today that is `UploadPlugin.vue` via `SmartFileUploader`.
	const maxBytes = allowDirect
		? effectiveUploadBytes(file)
		: uploadLimits.data?.max_upload_bytes || 0

	if (maxBytes && file.size > maxBytes) {
		return __('This file exceeds the maximum size of {0} MB.').format(
			Math.round(maxBytes / (1024 * 1024))
		)
	}
}

export function formatNumberIntoCurrency(number, currency) {
	if (number) {
		return number.toLocaleString(userLocale(), {
			maximumFractionDigits: 0,
			style: 'currency',
			currency: currency,
		})
	}
	return ''
}

// create a function that formats numbers in thousands to k

export function formatAmount(amount) {
	if (amount > 999) {
		return (amount / 1000).toFixed(1) + 'k'
	}
	return amount
}

export function convertToTitleCase(str) {
	if (!str) {
		return ''
	}

	return str
		.toLowerCase()
		.split(' ')
		.map(function (word) {
			return word.charAt(0).toUpperCase().concat(word.substr(1))
		})
		.join(' ')
}
export function getFileSize(file_size) {
	let value = parseInt(file_size)
	if (value > 1048576) {
		return (value / 1048576).toFixed(2) + 'M'
	} else if (value > 1024) {
		return (value / 1024).toFixed(2) + 'K'
	}
	return value
}

export function showToast(title, text, icon, iconClasses = null) {
	if (!iconClasses) {
		if (icon == 'check') {
			iconClasses = 'bg-surface-green-3 text-ink-white rounded-md p-px'
		} else if (icon == 'alert-circle') {
			iconClasses = 'bg-surface-amber-3 text-ink-white rounded-md p-px'
		} else {
			iconClasses = 'bg-surface-red-5 text-ink-white rounded-md p-px'
		}
	}
	createToast({
		title: title,
		text: htmlToText(text),
		icon: icon,
		iconClasses: iconClasses,
		position: icon == 'check' ? 'bottom-right' : 'top-center',
		timeout: 5,
	})
}

export function getImgDimensions(imgSrc) {
	return new Promise((resolve) => {
		let img = new Image()
		img.onload = function () {
			let { width, height } = img
			resolve({ width, height, ratio: width / height })
		}
		img.src = imgSrc
	})
}

export function updateDocumentTitle(meta) {
	watch(
		() => meta,
		(meta) => {
			if (!meta.value.title) return
			if (meta.value.title && meta.value.subtitle) {
				document.title = `${meta.value.title} | ${meta.value.subtitle}`
				return
			}
			if (meta.value.title) {
				document.title = `${meta.value.title}`
				return
			}
		},
		{ immediate: true, deep: true }
	)
}

/**
 * Plain text from untrusted HTML (p008 F3).
 *
 * The old form built a detached `<div>` and assigned `innerHTML`. Detached is
 * not inert: the parser still builds the nodes and `<img src=x onerror=...>`
 * fires, so every "just strip the tags" helper was an execution sink. A
 * `DOMParser` document is inert -- nothing loads, nothing runs -- and it is the
 * only correct way to read text out of HTML you did not author.
 *
 * `<br>` becomes a newline. The detached-div version dropped it entirely, so
 * `a<br>b` came back as `ab`; Frappe's `_server_messages` are full of them.
 */
/**
 * Say which assessments a move re-filed on another competency, or null when
 * none did. The server returns `[{title, from, to}]` (ADR 079 decision 8).
 */
export function refiledMessage(refiled) {
	if (!refiled?.length) return null
	return refiled
		.map((r) =>
			r.from
				? __('{0} moved from {1} to {2}', [r.title, r.from, r.to])
				: __('{0} is now filed under {1}', [r.title, r.to])
		)
		.join('; ')
}

export function htmlToText(html) {
	const doc = new DOMParser().parseFromString(String(html ?? ''), 'text/html')
	doc.querySelectorAll('br').forEach((br) => br.replaceWith('\n'))
	return doc.body.textContent || ''
}

// `media.captions`: the lesson's caption tracks, for the videos its blocks play (102 §6).
export const getEditorTools = (course = null, courseName = null, lesson = null, media = {}) => {
	const captions = media?.captions || []
	return {
		// Reflection blocks resolve what they cover from their lesson (ADR 079).
		selfAssessment: { class: SelfAssessment, config: { lesson } },
		developmentPlan: { class: DevelopmentPlan, config: { lesson } },
		header: {
			class: Header,
			config: {
				placeholder: 'Header',
			},
		},
		assignment: { class: Assignment, config: { course: course} },
		quiz: { class: Quiz, config: { course: course} },
		exam: { class: Exam, config: { course: course} },
		discussionActivity: { class: DiscussionActivity, config: { course: course,
                courseName: courseName} },
		oralActivity: { class: OralActivity, config: { course: course, courseName: courseName } },
		feedbackActivity: { class: FeedbackActivity, config: { course: course, courseName: courseName } },
		// The lesson gates a streamed lecture and its downloads (video_stream.py).
		upload: { class: Upload, config: { captions, lesson } },
		markdown: {
			class: Markdown,
			inlineToolbar: true,
		},
		image: AltImage,
		table: {
			class: Table,
			inlineToolbar: true,
		},
		paragraph: {
			class: Paragraph,
			inlineToolbar: true,
			config: {
				preserveBlank: true,
			},
		},
		codeBox: {
			class: CodeBox,
			// No themeURL: the stylesheet is imported above, so vite bundles it
			// and it is served from this origin (p010 H12, p005a A03-3).
			config: {
				themeName: 'atom-one-dark',
				useDefaultTheme: 'dark',
			},
		},
		list: {
			class: NestedList,
			inlineToolbar: true,
			config: {
				defaultStyle: 'ordered',
			},
		},
		inlineCode: {
			class: InlineCode,
			shortcut: 'CMD+SHIFT+M',
		},
		embed: {
			class: Embed,
			inlineToolbar: true,
			config: {
				services: {
					youtube: {
						regex: /(?:https?:\/\/)?(?:www\.)?(?:(?:youtu\.be\/)|(?:youtube\.com)\/(?:v\/|u\/\w\/|embed\/|watch))(?:(?:\?v=)?([^#&?=]*))?((?:[?&]\w*=\w*)*)/,
						embedUrl:
							'https://www.youtube.com/embed/<%= remote_id %>',
						html: '<iframe style="width:100%; height: 30rem;" frameborder="0" allowfullscreen></iframe>',
						height: 320,
						width: 580,
						id: ([id, params]) => {
							if (!params && id) {
								return id
							}

							const paramsMap = {
								start: 'start',
								end: 'end',
								t: 'start',
								// eslint-disable-next-line camelcase
								time_continue: 'start',
								list: 'list',
							}

							let newParams = params
								.slice(1)
								.split('&')
								.map((param) => {
									const [name, value] = param.split('=')

									if (!id && name === 'v') {
										id = value

										return null
									}

									if (!paramsMap[name]) {
										return null
									}

									if (
										value === 'LL' ||
										value.startsWith('RDMM') ||
										value.startsWith('FL')
									) {
										return null
									}

									return `${paramsMap[name]}=${value}`
								})
								.filter((param) => !!param)

							return id + '?' + newParams.join('&')
						},
					},
					vimeo: true,
					codepen: true,
					aparat: {
						regex: /(?:http[s]?:\/\/)?(?:www.)?aparat\.com\/v\/([^\/\?\&]+)\/?/,
						embedUrl:
							'https://www.aparat.com/video/video/embed/videohash/<%= remote_id %>/vt/frame',
						html: '<iframe style="margin: 0 auto; width: 100%; height: 25rem;" frameborder="0" scrolling="no" allowtransparency="true"></iframe>',
						height: 300,
						width: 600,
					},
					github: true,
					slides: {
						regex: /https:\/\/docs\.google\.com\/presentation\/d\/([A-Za-z0-9_-]+)\/pub/,
						embedUrl:
							'https://docs.google.com/presentation/d/<%= remote_id %>/embed',
						html: "<iframe style='width: 100%; height: 30rem; border: 1px solid #D3D3D3; border-radius: 12px; margin: 1rem 0' frameborder='0' allowfullscreen='true'></iframe>",
					},
					drive: {
						regex: /https:\/\/drive\.google\.com\/file\/d\/([A-Za-z0-9_-]+)\/view(\?.+)?/,
						embedUrl:
							'https://drive.google.com/file/d/<%= remote_id %>/preview',
						html: "<iframe style='width: 100%; height: 25rem; border: 1px solid #D3D3D3; border-radius: 12px;' frameborder='0' allowfullscreen='true'></iframe>",
					},
					docsPublic: {
						regex: /https:\/\/docs\.google\.com\/document\/d\/([A-Za-z0-9_-]+)\/edit(\?.+)?/,
						embedUrl:
							'https://docs.google.com/document/d/<%= remote_id %>/preview',
						html: "<iframe style='width: 100%; height: 40rem; border: 1px solid #D3D3D3; border-radius: 12px;' frameborder='0' allowfullscreen='true'></iframe>",
					},
					sheetsPublic: {
						regex: /https:\/\/docs\.google\.com\/spreadsheets\/d\/([A-Za-z0-9_-]+)\/edit(\?.+)?/,
						embedUrl:
							'https://docs.google.com/spreadsheets/d/<%= remote_id %>/preview',
						html: "<iframe style='width: 100%; height: 40rem; border: 1px solid #D3D3D3; border-radius: 12px;' frameborder='0' allowfullscreen='true'></iframe>",
					},
					slidesPublic: {
						regex: /https:\/\/docs\.google\.com\/presentation\/d\/([A-Za-z0-9_-]+)\/edit(\?.+)?/,
						embedUrl:
							'https://docs.google.com/presentation/d/<%= remote_id %>/embed',
						html: "<iframe style='width: 100%; height: 30rem; border: 1px solid #D3D3D3; border-radius: 12px; margin: 1rem 0;' frameborder='0' allowfullscreen='true'></iframe>",
					},
					codesandbox: {
						regex: /^https:\/\/codesandbox\.io\/(?:embed\/)?([A-Za-z0-9_-]+)(?:\?[^\/]*)?$/,
						embedUrl:
							'https://codesandbox.io/embed/<%= remote_id %>?view=editor+%2B+preview&module=%2Findex.html',
						html: "<iframe style='width: 100%; height: 500px; border: 0; border-radius: 4px; overflow: hidden;' sandbox='allow-mods allow-forms allow-popups allow-scripts allow-same-origin' frameborder='0' allowfullscreen='true'></iframe>",
					},
				},
			},
		},
		iframe: {
			class: IframeEmbed,
		},
		recordVideo: {
			class: VideoRecord,
			config: { captions },
		},
		folder: {
			class: FolderTool,
			config: {
				placeholder: 'Add a folder with files',
				uploadEndpoint: '/api/upload-folder', // Example endpoint for folder uploads
				renderFiles: (files) => {
					return files.map(file => `<a href="${file.url}" download>${file.name}</a>`).join('<br>');
				},
			},
		},
	}
}

export function getTimezones() {
	return [
		'Pacific/Midway',
		'Pacific/Pago_Pago',
		'Pacific/Honolulu',
		'America/Anchorage',
		'America/Vancouver',
		'America/Los_Angeles',
		'America/Tijuana',
		'America/Edmonton',
		'America/Denver',
		'America/Phoenix',
		'America/Mazatlan',
		'America/Winnipeg',
		'America/Regina',
		'America/Chicago',
		'America/Mexico_City',
		'America/Guatemala',
		'America/El_Salvador',
		'America/Managua',
		'America/Costa_Rica',
		'America/Montreal',
		'America/New_York',
		'America/Indianapolis',
		'America/Panama',
		'America/Bogota',
		'America/Lima',
		'America/Halifax',
		'America/Puerto_Rico',
		'America/Caracas',
		'America/Santiago',
		'America/St_Johns',
		'America/Montevideo',
		'America/Araguaina',
		'America/Argentina/Buenos_Aires',
		'America/Godthab',
		'America/Sao_Paulo',
		'Atlantic/Azores',
		'Canada/Atlantic',
		'Atlantic/Cape_Verde',
		'UTC',
		'Etc/Greenwich',
		'Europe/Belgrade',
		'CET',
		'Atlantic/Reykjavik',
		'Europe/Dublin',
		'Europe/London',
		'Europe/Lisbon',
		'Africa/Casablanca',
		'Africa/Nouakchott',
		'Europe/Oslo',
		'Europe/Copenhagen',
		'Europe/Brussels',
		'Europe/Berlin',
		'Europe/Helsinki',
		'Europe/Amsterdam',
		'Europe/Rome',
		'Europe/Stockholm',
		'Europe/Vienna',
		'Europe/Luxembourg',
		'Europe/Paris',
		'Europe/Zurich',
		'Europe/Madrid',
		'Africa/Bangui',
		'Africa/Algiers',
		'Africa/Tunis',
		'Africa/Harare',
		'Africa/Nairobi',
		'Europe/Warsaw',
		'Europe/Prague',
		'Europe/Budapest',
		'Europe/Sofia',
		'Europe/Istanbul',
		'Europe/Athens',
		'Europe/Bucharest',
		'Asia/Nicosia',
		'Asia/Beirut',
		'Asia/Damascus',
		'Asia/Jerusalem',
		'Asia/Amman',
		'Africa/Tripoli',
		'Africa/Cairo',
		'Africa/Johannesburg',
		'Europe/Moscow',
		'Asia/Baghdad',
		'Asia/Kuwait',
		'Asia/Riyadh',
		'Asia/Bahrain',
		'Asia/Qatar',
		'Asia/Aden',
		'Asia/Tehran',
		'Africa/Khartoum',
		'Africa/Djibouti',
		'Africa/Mogadishu',
		'Asia/Dubai',
		'Asia/Muscat',
		'Asia/Baku',
		'Asia/Kabul',
		'Asia/Yekaterinburg',
		'Asia/Tashkent',
		'Asia/Calcutta',
		'Asia/Kathmandu',
		'Asia/Novosibirsk',
		'Asia/Almaty',
		'Asia/Dacca',
		'Asia/Krasnoyarsk',
		'Asia/Dhaka',
		'Asia/Bangkok',
		'Asia/Saigon',
		'Asia/Jakarta',
		'Asia/Irkutsk',
		'Asia/Shanghai',
		'Asia/Hong_Kong',
		'Asia/Taipei',
		'Asia/Kuala_Lumpur',
		'Asia/Singapore',
		'Australia/Perth',
		'Asia/Yakutsk',
		'Asia/Seoul',
		'Asia/Tokyo',
		'Australia/Darwin',
		'Australia/Adelaide',
		'Asia/Vladivostok',
		'Pacific/Port_Moresby',
		'Australia/Brisbane',
		'Australia/Sydney',
		'Australia/Hobart',
		'Asia/Magadan',
		'SST',
		'Pacific/Noumea',
		'Asia/Kamchatka',
		'Pacific/Fiji',
		'Pacific/Auckland',
		'Asia/Kolkata',
		'Europe/Kiev',
		'America/Tegucigalpa',
		'Pacific/Apia',
	]
}

export function getUserTimezone() {
	try {
		const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone
		const supportedTimezones = getTimezones()

		if (supportedTimezones.includes(timezone)) {
			return timezone // e.g., 'Asia/Calcutta', 'America/New_York', etc.
		} else {
			throw Error('unsupported timezone')
		}
	} catch (error) {
		console.error('Error getting timezone:', error)
		return null
	}
}

export function getSidebarLinks() {
	return [
		{
			label: 'Courses',
			icon: 'BookOpen',
			to: 'Courses',
			activeFor: [
				'Courses',
				'CourseDetail',
				'Lesson',
				'CourseForm',
				'LessonForm',
			],
		},

		{
			label: 'Statistics',
			icon: 'TrendingUp',
			to: 'Statistics',
			activeFor: ['Statistics'],
		},
	]
}

// Frappe date_format → dayjs token mapping
const FRAPPE_TO_DAYJS = {
	'yyyy-mm-dd': 'YYYY-MM-DD',
	'dd-mm-yyyy': 'DD-MM-YYYY',
	'dd/mm/yyyy': 'DD/MM/YYYY',
	'dd.mm.yyyy': 'DD.MM.YYYY',
	'mm/dd/yyyy': 'MM/DD/YYYY',
	'mm-dd-yyyy': 'MM-DD-YYYY',
}

export function formatDate(dateStr) {
	if (!dateStr) return '-'
	const fmt = FRAPPE_TO_DAYJS[window.__dateFormat] || 'YYYY-MM-DD'
	return dayjs(dateStr).format(fmt)
}

export function getFormattedDateRange(
	startDate,
	endDate,
	format = 'DD MMM YYYY'
) {
	if (startDate === endDate) {
		return dayjs(startDate).format(format)
	}
	return `${dayjs(startDate).format(format)} - ${dayjs(endDate).format(
		format
	)}`
}

export function getLineStartPosition(string, position) {
	const charLength = 1
	let char = ''

	while (char !== '\n' && position > 0) {
		position = position - charLength
		char = string.substr(position, charLength)
	}

	if (char === '\n') {
		position += 1
	}

	return position
}

export function singularize(word) {
	const endings = {
		ves: 'fe',
		ies: 'y',
		i: 'us',
		zes: 'ze',
		ses: 's',
		es: 'e',
		s: '',
	}
	return word.replace(
		new RegExp(`(${Object.keys(endings).join('|')})$`),
		(r) => endings[r]
	)
}

export const validateFile = (file) => {
	let extension = file.name.split('.').pop().toLowerCase()
	if (!['jpg', 'jpeg', 'png', 'webp'].includes(extension)) {
		return __('Only image file is allowed.')
	}
}

export const escapeHTML = (text) => {
	if (!text) return ''
	let escape_html_mapping = {
		'&': '&amp;',
		'<': '&lt;',
		'>': '&gt;',
		'"': '&quot;',
		"'": '&#39;',
		'`': '&#x60;',
		'=': '&#x3D;',
	}

	return String(text).replace(
		/[&<>"'`=]/g,
		(char) => escape_html_mapping[char] || char
	)
}
