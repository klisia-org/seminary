<template>
	<PageHeader :title="__('Inbox')">
		<template #actions>
			<Button
				v-if="canCompose"
				variant="solid"
				:label="__('Compose')"
				@click="openCompose"
			>
				<template #prefix><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="size-4"><path d="M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" /><path d="M18.4 2.6a2.1 2.1 0 0 1 3 3L12 15l-4 1 1-4Z" /></svg></template>
			</Button>
			<Button
				v-if="unread > 0 && box === 'inbox'"
				variant="subtle"
				:label="__('Mark all read')"
				@click="markAllRead"
			/>
		</template>
		<template #tabs>
			<PageTabs :tabs="tabs" v-model="box" :label="__('Mailboxes')" />
		</template>
	</PageHeader>

	<div class="mx-auto w-full max-w-3xl px-5 pt-4">
		<div class="flex flex-wrap items-center gap-2">
			<select :aria-label="__('Channel')"
				v-model="channelFilter"
				class="rounded-md border-outline-gray-2 bg-surface-white text-sm text-ink-gray-7 focus:ring-0"
			>
				<option value="">{{ __('All channels') }}</option>
				<option v-for="c in channels" :key="c" :value="c">{{ __(c) }}</option>
			</select>
			<select :aria-label="__('Category')"
				v-model="categoryFilter"
				class="rounded-md border-outline-gray-2 bg-surface-white text-sm text-ink-gray-7 focus:ring-0"
			>
				<option value="">{{ __('All categories') }}</option>
				<option v-for="c in categories" :key="c" :value="c">{{ __(c) }}</option>
			</select>
			<label
				v-if="box === 'inbox'"
				class="flex items-center gap-1.5 text-sm text-ink-gray-7"
			>
				<input v-model="unreadOnly" type="checkbox" class="rounded" />
				{{ __('Unread only') }}
			</label>
		</div>
	</div>

	<div v-if="inbox.loading && !inbox.data" class="p-5 text-ink-gray-5">
		{{ __('Loading messages...') }}
	</div>

	<div
		v-else-if="!messages.length"
		class="mt-32 md:mt-52 mx-auto w-3/4 md:w-1/2 space-y-2 p-5 text-center text-ink-gray-5"
	>
		<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="mx-auto size-10 stroke-1 text-ink-gray-4"><polyline points="22 12 16 12 14 15 10 15 8 12 2 12" /><path d="M5.5 5.1 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.5-6.9A2 2 0 0 0 16.8 4H7.2a2 2 0 0 0-1.7 1.1z" /></svg>
		<div class="text-xl font-medium">{{ __('No messages') }}</div>
		<div class="leading-5">
			{{ emptyText || __('Messages from the seminary will appear here.') }}
		</div>
	</div>

	<div v-else class="mx-auto w-full max-w-3xl space-y-3 p-5">
		<article
			v-for="msg in messages"
			:id="`inbox-msg-${msg.name}`"
			:key="msg.name"
			class="cursor-pointer rounded-lg border border-outline-gray-1 bg-surface-white p-4 shadow-sm"
			role="button"
			tabindex="0"
			:aria-expanded="expanded.has(msg.name)"
			@click="toggle(msg)"
			@keydown.enter.self.prevent="toggle(msg)"
			@keydown.space.self.prevent="toggle(msg)"
		>
			<header class="flex items-baseline justify-between gap-3">
				<div class="flex min-w-0 items-center gap-2">
					<span
						v-if="box === 'inbox' && !msg.read_at"
						class="size-2 shrink-0 rounded-full bg-surface-blue-3"
					></span>
					<h3
						class="truncate text-base text-ink-gray-8"
						:class="box === 'inbox' && !msg.read_at ? 'font-semibold' : 'font-medium'"
					>
						{{ msg.subject || __('(no subject)') }}
					</h3>
				</div>
				<span class="shrink-0 text-xs text-ink-gray-5">
					{{ (timeAgo || relativeTime)(msg.sent_at || msg.creation) }}
				</span>
			</header>
			<div class="mt-1 flex flex-wrap items-center gap-2 text-xs text-ink-gray-5">
				<span v-if="box === 'inbox' && msg.sender_name">
					{{ __('From') }} {{ msg.sender_name }}
				</span>
				<span v-if="box === 'sent' && msg.person_name">
					{{ __('To') }} {{ msg.person_name }}
				</span>
				<span class="rounded bg-surface-gray-2 px-1.5 py-0.5">{{ __(msg.channel) }}</span>
				<span v-if="msg.category" class="rounded bg-surface-gray-2 px-1.5 py-0.5">
					{{ __(msg.category) }}
				</span>
				<span v-if="box === 'sent'" class="rounded bg-surface-gray-2 px-1.5 py-0.5">
					{{ __(msg.status) }}
				</span>
				<span v-if="msg.reference_doctype" class="truncate">
					{{ __(msg.reference_doctype) }} · {{ msg.reference_name }}
				</span>
			</div>
			<component
				:is="html || PlainText"
				v-if="expanded.has(msg.name)"
				class="prose prose-sm mt-3 max-w-none text-ink-gray-7"
				:html="msg.message"
				@click.stop
			/>
			<div
				v-if="expanded.has(msg.name) && canReply(msg)"
				class="mt-3"
				@click.stop
			>
				<Button variant="subtle" size="sm" :label="__('Reply')" @click="openReply(msg)">
					<template #prefix><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="size-4"><polyline points="9 17 4 12 9 7" /><path d="M20 18v-2a4 4 0 0 0-4-4H4" /></svg></template>
				</Button>
			</div>
		</article>
	</div>

	<Dialog v-model="showCompose" :options="composeDialogOptions">
		<template #body-content>
			<div class="flex flex-col gap-4">
				<div v-if="scope.data?.courses?.length">
					<div class="mb-1.5 text-sm text-ink-gray-5">{{ __('Course (optional filter)') }}</div>
					<select :aria-label="__('Course (optional filter)')"
						v-model="compose.course"
						class="w-full rounded-md border-outline-gray-2 bg-surface-white text-sm text-ink-gray-7 focus:ring-0"
					>
						<option value="">{{ __('All my courses') }}</option>
						<option v-for="c in scope.data.courses" :key="c.value" :value="c.value">
							{{ c.label }}
						</option>
					</select>
				</div>
				<div>
					<div class="mb-1.5 flex items-center justify-between text-sm text-ink-gray-5">
						<span>
							{{ __('To') }} <span class="text-ink-red-3">*</span>
							<span v-if="selectedCount" class="ml-1 text-xs">
								({{ selectedCount }} {{ __('selected') }})
							</span>
						</span>
						<label
							v-if="scope.data?.staff && studentCount"
							class="flex items-center gap-1.5 text-sm text-ink-gray-7"
						>
							<input v-model="compose.allStudents" type="checkbox" class="rounded" />
							{{ __('All students') }} ({{ studentCount }})
						</label>
					</div>
					<Input
						:value="recipientSearch"
						:debounce="200"
						type="text"
						class="mb-1.5"
						:placeholder="__('Search recipients...')"
						:aria-label="__('Search recipients...')"
						@input="(v) => (recipientSearch = v)"
					/>
					<div
						class="max-h-56 space-y-1 overflow-y-auto rounded-md border border-outline-gray-2 p-2"
					>
						<div v-if="scope.loading" class="text-sm text-ink-gray-5">
							{{ __('Loading...') }}
						</div>
						<details
							v-for="group in recipientGroups"
							:key="group.name + '|' + expandGroups"
							:open="expandGroups"
							class="group"
						>
							<summary
								class="flex w-full cursor-pointer list-none items-center gap-1.5 rounded px-1 py-1 text-left hover:bg-surface-gray-1"
							>
								<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"
									class="size-3.5 text-ink-gray-5 group-open:rotate-90"><path d="m9 18 6-6-6-6" /></svg>
								<span
									class="text-xs font-medium uppercase tracking-wide text-ink-gray-5"
								>
									{{ __(group.name) }}
								</span>
								<span class="text-xs text-ink-gray-4">({{ group.items.length }})</span>
								<span
									v-if="groupSelectedCount(group)"
									class="ml-auto rounded-full bg-surface-blue-2 px-1.5 text-xs text-ink-blue-3"
								>
									{{ groupSelectedCount(group) }}
								</span>
							</summary>
							<div class="pl-5">
								<label
									v-for="r in group.items"
									:key="r.person"
									class="flex items-center gap-2 rounded px-1 py-0.5 text-sm text-ink-gray-8"
									:class="
										compose.allStudents && r.kind === 'Student'
											? 'opacity-50'
											: 'cursor-pointer hover:bg-surface-gray-1'
									"
								>
									<input
										v-model="compose.recipients"
										type="checkbox"
										:value="r.person"
										class="rounded"
										:disabled="compose.allStudents && r.kind === 'Student'"
									/>
									<span class="truncate">
										{{ r.label }}
										<span v-if="r.courses?.length" class="text-xs text-ink-gray-5">
											— {{ r.courses.join(', ') }}
										</span>
									</span>
								</label>
							</div>
						</details>
						<div
							v-if="!scope.loading && !recipientGroups.length"
							class="text-sm text-ink-gray-5"
						>
							{{
								scope.data?.recipients?.length
									? __('No recipients match your search.')
									: __('No recipients available.')
							}}
						</div>
					</div>
				</div>
				<div>
					<label for="inbox-compose-subject" class="mb-1.5 block text-sm text-ink-gray-5">{{ __('Subject') }}</label>
					<Input id="inbox-compose-subject" type="text" v-model="compose.subject" />
				</div>
				<div>
					<div class="mb-1.5 text-sm text-ink-gray-5">
						{{ __('Message') }} <span class="text-ink-red-3">*</span>
					</div>
					<component
						:is="editor"
						v-if="editor"
						:id="'compose-' + composeKey"
						:content="composeInitialMessage"
						:teleport="false"
						:uploadFunction="privateImageUpload"
						:placeholder="__('Write your message...')"
						@change="onComposeMessage"
					/>
					<TextEditor
						v-else
						:key="'compose-' + composeKey"
						:content="composeInitialMessage"
						:upload-function="privateImageUpload"
						:placeholder="__('Write your message...')"
						:fixed-menu="true"
						editor-class="prose-sm min-h-[7rem] max-w-none rounded-b-md border border-t-0 border-outline-gray-2 px-3 py-2"
						@change="onComposeMessage"
					/>
				</div>
				<div>
					<div class="mb-1.5 text-sm text-ink-gray-5">{{ __('Attachments') }}</div>
					<FileUploader
						:upload-args="{ folder: 'Home/Attachments', private: 1 }"
						:validate-file="validateFile"
						@success="onAttach"
					>
						<template #default="{ uploading, progress, openFileSelector }">
							<Button
								variant="outline"
								:loading="uploading"
								:label="
									uploading
										? __('Uploading {0}%').format(progress)
										: __('Attach file')
								"
								@click="openFileSelector"
							>
								<template #prefix><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="size-4"><path d="m21.4 11.1-9.2 9.2a6 6 0 0 1-8.5-8.5l8.6-8.6a4 4 0 0 1 5.7 5.7l-8.6 8.6a2 2 0 0 1-2.8-2.8l8.5-8.5" /></svg></template>
							</Button>
						</template>
					</FileUploader>
					<ul v-if="compose.attachments.length" class="mt-2 space-y-1">
						<li
							v-for="(a, i) in compose.attachments"
							:key="a.file_url"
							class="flex items-center gap-2 text-sm text-ink-gray-7"
						>
							<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="size-3.5 shrink-0 text-ink-gray-4"><path d="m21.4 11.1-9.2 9.2a6 6 0 0 1-8.5-8.5l8.6-8.6a4 4 0 0 1 5.7 5.7l-8.6 8.6a2 2 0 0 1-2.8-2.8l8.5-8.5" /></svg>
							<span class="truncate">{{ a.file_name }}</span>
							<button
								class="ml-auto text-ink-gray-4 hover:text-ink-red-3"
								:title="__('Remove')"
								@click="compose.attachments.splice(i, 1)"
							>
								<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="size-4"><path d="M18 6 6 18" /><path d="m6 6 12 12" /></svg>
							</button>
						</li>
					</ul>
				</div>
			</div>
		</template>
	</Dialog>

	<Dialog v-model="showReply" :options="replyDialogOptions">
		<template #body-content>
			<label for="inbox-reply-text" class="mb-1.5 block text-sm text-ink-gray-5">
				{{ __('Reply to') }} {{ replyTo?.sender_name }}
			</label>
			<textarea
				id="inbox-reply-text"
				v-model="replyText"
				rows="5"
				class="w-full rounded-md border-outline-gray-2 bg-surface-white text-sm text-ink-gray-8 focus:ring-0"
				:placeholder="__('Write your reply...')"
			></textarea>
		</template>
	</Dialog>
</template>

<script setup>
import { computed, h, nextTick, reactive, ref, watch, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { Button, Dialog, Input, FileUploader, TextEditor, createResource, toast } from 'frappe-ui'
import { useFileUpload } from 'frappe-ui/src/utils/useFileUpload'
import PageHeader from '../PageHeader.vue'
import PageTabs from '../PageTabs.vue'
import { useTabParam } from '../../composables/useTabParam.js'
import { __ } from '../../translation.js'
import { userLocale } from '../../i18n.js'

// The inbox (ADR 043, 070), shared by every portal (privatedocs p036). What only the host has
// comes in as props: its rich-text editor, its HTML sanitiser, its time format and upload check.
const props = defineProps({
	canCompose: { type: Boolean, default: false },
	// A component taking `html`, which sanitises before rendering. Without one, messages show as
	// plain text: the inbox never renders unsanitised HTML.
	html: { type: Object, default: null },
	// A component like seminary's RichTextEditor (id, content, teleport, uploadFunction,
	// placeholder, @change); frappe-ui's TextEditor otherwise.
	editor: { type: Object, default: null },
	timeAgo: { type: Function, default: null },
	validateFile: { type: Function, default: undefined },
	emptyText: { type: String, default: '' },
})

const PlainText = (p) =>
	h('div', { class: 'whitespace-pre-wrap' }, String(p.html || '').replace(/<[^>]*>/g, ' ').replace(/[ \t]+/g, ' ').trim())
PlainText.props = ['html']

// A naive datetime from the server is in the site's zone (window.site_time_zone, which the
// portals' boot sets), not the browser's.
function siteInstant(value) {
	const text = String(value).trim().replace(' ', 'T')
	const zone = typeof window !== 'undefined' ? window.site_time_zone : null
	if (!zone || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?$/.test(text)) return new Date(text)
	const asUtc = new Date(text + 'Z')
	try {
		const parts = Object.fromEntries(
			new Intl.DateTimeFormat('en-US', {
				timeZone: zone,
				hourCycle: 'h23',
				year: 'numeric',
				month: '2-digit',
				day: '2-digit',
				hour: '2-digit',
				minute: '2-digit',
				second: '2-digit',
			})
				.formatToParts(asUtc)
				.map((p) => [p.type, p.value]),
		)
		const zoned = Date.UTC(parts.year, parts.month - 1, parts.day, parts.hour, parts.minute, parts.second)
		return new Date(asUtc.getTime() - (zoned - asUtc.getTime()))
	} catch {
		return new Date(text)
	}
}

function relativeTime(value) {
	if (!value) return ''
	const seconds = Math.round((siteInstant(value) - new Date()) / 1000)
	const units = [
		['year', 31536000],
		['month', 2592000],
		['day', 86400],
		['hour', 3600],
		['minute', 60],
	]
	const rtf = new Intl.RelativeTimeFormat(userLocale(), { numeric: 'auto' })
	for (const [unit, size] of units) {
		if (Math.abs(seconds) >= size) return rtf.format(Math.round(seconds / size), unit)
	}
	return rtf.format(0, 'minute')
}

// The host apps' old {title, icon} toasts, on frappe-ui's toast.
function createToast({ title, icon }) {
	if (icon === 'check') toast.success(title)
	else if (icon === 'alert-circle' && toast.warning) toast.warning(title)
	else toast.error(title)
}

// Inline images in a portal message must upload PRIVATE (they're attached to the
// recipient's log and served by doc-permission, never made public).
function privateImageUpload(file) {
	return useFileUpload().upload(file, { private: true })
}


// Received/Sent are two collections, not a mode -- "look at what I sent you" is
// a link worth having -- so they are addressable tabs (ADR 075). The unread
// count rides on the tab it belongs to.
const tabs = computed(() => [
	{ key: 'inbox', label: __('Received'), count: unread.value || undefined },
	{ key: 'sent', label: __('Sent') },
])
const box = useTabParam(['inbox', 'sent'], 'inbox')
const channelFilter = ref('')
const categoryFilter = ref('')
const unreadOnly = ref(false)
const expanded = ref(new Set())
const channels = ['In-App', 'Email', 'SMS', 'WhatsApp', 'Telegram']
const categories = ['Transactional', 'Academic', 'Community', 'Promotional', 'Emergency']

const inbox = createResource({
	url: 'seminary.seminary.comms.get_my_inbox',
	makeParams: () => ({
		channel: channelFilter.value || null,
		category: categoryFilter.value || null,
		unread_only: unreadOnly.value ? 1 : 0,
		box: box.value,
	}),
	auto: true,
})

watch([channelFilter, categoryFilter, unreadOnly, box], () => inbox.fetch())

const messages = computed(() => inbox.data?.messages || [])
const unread = computed(() => inbox.data?.unread || 0)
const canCompose = computed(() => props.canCompose)

const markRead = createResource({ url: 'seminary.seminary.comms.mark_inbox_read' })
const markAll = createResource({
	url: 'seminary.seminary.comms.mark_all_inbox_read',
	onSuccess: () => inbox.fetch(),
})

function toggle(msg) {
	const open = new Set(expanded.value)
	if (open.has(msg.name)) {
		open.delete(msg.name)
	} else {
		open.add(msg.name)
		if (box.value === 'inbox' && !msg.read_at) {
			msg.read_at = new Date().toISOString()
			if (inbox.data) inbox.data.unread = Math.max(0, inbox.data.unread - 1)
			markRead.submit({ name: msg.name })
		}
	}
	expanded.value = open
}

function markAllRead() {
	markAll.submit()
}

// ----- compose -----

const showCompose = ref(false)
const composeKey = ref(0)
// Drives the recipient filter. The field updates this via @input (frappe-ui's
// <Input> only emits update:modelValue on change/blur, not while typing), with
// frappe-ui's own :debounce coalescing the re-renders.
const recipientSearch = ref('')
const compose = reactive({
	course: '',
	recipients: [],
	allStudents: false,
	subject: '',
	message: '',
	attachments: [],
})

const scope = createResource({
	url: 'seminary.seminary.comms.get_my_messaging_scope',
	makeParams: () => ({ course: compose.course || null }),
})

watch(
	() => compose.course,
	() => {
		compose.recipients = []
		compose.allStudents = false
		scope.fetch()
	}
)

// Recipients grouped by `group` (role / Instructors / Students / Support …).
// Group headings are alphabetical (Students last, as the catch-all roster);
// every group's members are sorted alphabetically by name.
const recipientGroups = computed(() => {
	const all = scope.data?.recipients || []
	const q = recipientSearch.value.trim().toLowerCase()
	const matched = q
		? all.filter((r) => (r.label || '').toLowerCase().includes(q))
		: all
	const buckets = {}
	for (const r of matched) {
		const g = r.group || 'Other'
		;(buckets[g] = buckets[g] || []).push(r)
	}
	const names = Object.keys(buckets)
		.filter((n) => n !== 'Students')
		.sort((a, b) => a.localeCompare(b))
	if (buckets['Students']) names.push('Students')
	return names.map((name) => ({
		name,
		items: [...buckets[name]].sort((a, b) =>
			(a.label || '').localeCompare(b.label || '')
		),
	}))
})

// Collapse groups by default so a large roster stays light in the DOM; expand
// when the user is searching (filtered set is small) or the list is short.
const expandGroups = computed(
	() => !!recipientSearch.value || (scope.data?.recipients?.length || 0) <= 40
)

function groupSelectedCount(group) {
	if (compose.allStudents && group.name === 'Students') return group.items.length
	return group.items.filter((r) => compose.recipients.includes(r.person)).length
}

// The editor owns its content; we only seed it once per compose (via the keyed
// `composeInitialMessage`) and read edits back, so typing elsewhere never feeds
// reactive content back into the editor.
const composeInitialMessage = ref('')
function onComposeMessage(val) {
	compose.message = val
}

function onAttach(file) {
	compose.attachments.push({
		file_url: file.file_url,
		file_name: file.file_name || file.file_url,
	})
}

const studentCount = computed(
	() => (scope.data?.recipients || []).filter((r) => r.kind === 'Student').length
)
const selectedCount = computed(
	() => compose.recipients.length + (compose.allStudents ? studentCount.value : 0)
)

function openCompose(prefill = {}) {
	compose.course = prefill.course || ''
	// Pre-target a recipient (e.g. arriving from an instructor contact icon).
	// The id is validated server-side on send; the picker checkbox reflects it
	// once the scope resolves.
	compose.recipients = prefill.recipient ? [prefill.recipient] : []
	compose.allStudents = false
	compose.subject = ''
	compose.message = ''
	composeInitialMessage.value = ''
	compose.attachments = []
	recipientSearch.value = ''
	composeKey.value += 1
	scope.fetch()
	showCompose.value = true
}

// Deep-link from a contact icon: /inbox?compose=1&recipient=<Person>&course=<CS>
const route = useRoute()
onMounted(() => {
	if (route.query.compose) {
		openCompose({ recipient: route.query.recipient, course: route.query.course })
	}
})

// From a notification on the person's device: /inbox?message=<log>. Opens it
// once the list has it, and again when a notification is clicked while the
// portal is already open.
function openFromLink() {
	const name = route.query.message
	if (!name || box.value !== 'inbox' || expanded.value.has(name)) return
	const msg = messages.value.find((m) => m.name === name)
	if (!msg) return
	toggle(msg)
	nextTick(() => document.getElementById(`inbox-msg-${name}`)?.scrollIntoView({ block: 'center' }))
}
watch([() => route.query.message, messages], openFromLink)

const sendMessage = createResource({ url: 'seminary.seminary.comms.send_portal_message' })

const composeDialogOptions = computed(() => ({
	title: __('New Message'),
	size: 'lg',
	actions: [
		{
			label: __('Send'),
			variant: 'solid',
			onClick: (close) => submitCompose(close),
		},
		{
			label: __('Cancel'),
			variant: 'text',
			onClick: (close) => close(),
		},
	],
}))

// ----- reply -----

const showReply = ref(false)
const replyTo = ref(null)
const replyText = ref('')
const replyRes = createResource({
	url: 'seminary.seminary.comms.reply_portal_message',
	onSuccess: () => {
		showReply.value = false
		createToast({
			title: __('Reply sent'),
			icon: 'check',
			iconClasses: 'text-ink-green-3',
		})
		if (box.value === 'sent') inbox.fetch()
	},
	onError: (err) => {
		const msg = err?.messages?.join(', ') || err?.message
		createToast({
			title: msg || __('Could not send reply.'),
			icon: 'alert-circle',
			iconClasses: 'text-ink-red-3',
		})
	},
})

// Only person-to-person messages (Community) can be replied to; broadcasts /
// system notices have no individual sender within your messaging scope.
function canReply(msg) {
	// `can_reply` is the server's answer, not a guess: it asks whether the
	// reply would actually be permitted. Offering the button and then failing
	// on send is worse than not offering it (ADR 070).
	return box.value === 'inbox' && msg.category === 'Community' && msg.can_reply
}

function openReply(msg) {
	replyTo.value = msg
	replyText.value = ''
	showReply.value = true
}

const replyDialogOptions = computed(() => ({
	title: __('Reply'),
	actions: [
		{ label: __('Send'), variant: 'solid', onClick: () => submitReply() },
	],
}))

function submitReply() {
	if (!replyText.value.trim()) {
		createToast({ title: __('Write a reply.'), icon: 'alert-circle' })
		return
	}
	replyRes.submit({ in_reply_to: replyTo.value.name, message: replyText.value })
}

function submitCompose(close) {
	const hasText = compose.message.replace(/<[^>]*>/g, '').trim()
	if ((!compose.recipients.length && !compose.allStudents) || !hasText) {
		createToast({ title: __('Pick a recipient and write a message.'), icon: 'alert-circle' })
		return
	}
	sendMessage
		.submit({
			recipients: compose.recipients,
			all_students: compose.allStudents ? 1 : 0,
			subject: compose.subject,
			message: compose.message,
			course: compose.course || null,
			attachments: compose.attachments,
		})
		.then((r) => {
			close()
			createToast({
				title: __('Message sent to {0} recipient(s)').format(r?.sent ?? selectedCount.value),
				icon: 'check',
				iconClasses: 'text-ink-green-3',
			})
			if (box.value === 'sent') inbox.fetch()
		})
}
</script>

<style scoped>
.prose :deep(p) {
	margin: 0 0 0.5rem;
}
</style>
