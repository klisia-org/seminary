<template>
	<div class="rounded-lg border p-5 space-y-4 text-left">
		<div class="flex items-center gap-2 text-base font-semibold text-ink-gray-9">
			<UsersRound class="h-5 w-5 shrink-0" />
			{{ activityDoc.data?.title || __('Feedback from Others') }}
		</div>

		<!-- Staff: where to read and grade it -->
		<div v-if="isStaff" class="flex flex-wrap gap-2">
			<router-link v-if="gradeable.data" :to="{
				name: 'FeedbackActivitySubmissionCS',
				params: { courseName, activityID: activity },
			}">
				<Button variant="solid">{{ __('Submissions') }}</Button>
			</router-link>
			<p v-else class="text-sm text-ink-gray-5">
				{{ __('Students cannot send requests yet: add it to the section\'s Course Assessment as a Feedback criterion, with the day feedback closes.') }}
			</p>
			<router-link :to="{ name: 'FeedbackActivityForm', params: { activityID: activity } }">
				<Button>{{ __('Edit activity') }}</Button>
			</router-link>
			<router-link :to="{ name: 'CourseAssessment', params: { courseName } }">
				<Button :variant="gradeable.data ? 'outline' : 'solid'">{{ __('Configure Assessments') }}</Button>
			</router-link>
		</div>

		<!-- Student -->
		<p v-else-if="state.data && !state.data.gradeable"
			class="rounded-md bg-surface-amber-1 p-3 text-sm text-ink-amber-3">
			{{ __('This activity is not open yet. Your instructor still needs to add it to the course\'s assessments.') }}
		</p>
		<template v-else-if="state.data">
			<SafeHtml v-if="state.data.instructions" :html="state.data.instructions"
				class="ProseMirror prose prose-sm max-w-none !whitespace-normal text-ink-gray-8" />
			<div class="text-sm text-ink-gray-6 space-y-1">
				<div v-if="state.data.due_date">
					{{ __('Name your contacts by {0}.').format(formatWhen(state.data.due_date)) }}
				</div>
				<div v-if="state.data.closes_on">
					{{ __('Contacts can answer until {0}.').format(formatDay(state.data.closes_on)) }}
				</div>
				<div>{{ __('Your contacts\' answers go to your instructor. You see whether each one has answered, not what they said.') }}</div>
			</div>

			<!-- Sent: statuses, changes, grade and debrief -->
			<div v-if="state.data.submission" class="space-y-4">
				<div class="text-sm text-ink-green-3">
					{{ __('Requests sent {0}.').format(formatWhen(state.data.submission.submitted_on)) }}
				</div>
				<div v-for="role in state.data.roles" :key="role.role_label" class="space-y-2">
					<div class="text-sm font-medium text-ink-gray-8">
						{{ role.role_label }}
						<span class="font-normal text-ink-gray-5">· {{ limitText(role) }}</span>
					</div>
					<div v-for="r in requestsFor(role.role_label)" :key="r.name"
						class="rounded-md border p-3 text-sm space-y-2">
						<div class="flex flex-wrap items-center justify-between gap-2">
							<div>
								<span class="font-medium text-ink-gray-9">{{ r.full_name }}</span>
								<span class="text-ink-gray-5"> · {{ r.email }}</span>
							</div>
							<Badge :theme="statusTheme(r.status)">{{ statusLabel(r.status) }}</Badge>
						</div>
						<div v-if="r.can_change && editing !== r.name">
							<Button size="sm" @click="startEdit(r)">
								{{ r.status === 'Requested' ? __('Fix email or name someone else') : __('Name someone else') }}
							</Button>
						</div>
						<div v-if="editing === r.name" class="grid gap-2 md:grid-cols-3">
							<FormControl v-model="edit.full_name" :label="__('Name')" />
							<FormControl v-model="edit.email" type="email" :label="__('Email')" />
							<FormControl v-model="edit.relation" :label="__('How you know them')" />
							<div class="flex gap-2 md:col-span-3">
								<Button variant="solid" size="sm" :loading="busy" @click="saveEdit(r)">{{ __('Send') }}</Button>
								<Button size="sm" @click="editing = null">{{ __('Cancel') }}</Button>
							</div>
						</div>
					</div>
					<div v-if="state.data.open && requestsFor(role.role_label).length < role.max_contacts">
						<div v-if="adding === role.role_label" class="grid gap-2 md:grid-cols-3">
							<FormControl v-model="edit.full_name" :label="__('Name')" />
							<FormControl v-model="edit.email" type="email" :label="__('Email')" />
							<FormControl v-model="edit.relation" :label="__('How you know them')" />
							<div class="flex gap-2 md:col-span-3">
								<Button variant="solid" size="sm" :loading="busy" @click="saveAdd(role.role_label)">{{ __('Send') }}</Button>
								<Button size="sm" @click="adding = null">{{ __('Cancel') }}</Button>
							</div>
						</div>
						<Button v-else size="sm" variant="ghost" @click="startAdd(role.role_label)">
							<template #prefix><Plus class="h-4 w-4" /></template>
							{{ __('Ask another person') }}
						</Button>
					</div>
				</div>

				<div v-if="state.data.submission.status === 'Graded'" class="rounded-md bg-surface-gray-2 p-3 text-sm space-y-1">
					<div v-if="state.data.grading === 'Graded'" class="font-medium">
						{{ __('Grade: {0}').format(state.data.submission.grade) }}
					</div>
					<div v-else-if="state.data.grading === 'Complete/Incomplete'" class="font-medium">
						{{ __(state.data.submission.completion) }}
					</div>
					<SafeHtml v-if="state.data.submission.comments" :html="state.data.submission.comments" class="prose-sm" />
				</div>
				<div v-if="state.data.submission.debrief_mode" class="rounded-md border p-3 text-sm">
					<div class="font-medium text-ink-gray-8">{{ debriefTitle(state.data.submission.debrief_mode) }}</div>
					<div v-if="state.data.submission.debrief_on" class="text-ink-gray-7">
						{{ formatWhen(state.data.submission.debrief_on) }}
					</div>
					<div v-if="state.data.submission.debrief_place" class="text-ink-gray-7 break-all">
						<a v-if="isLink(state.data.submission.debrief_place)" :href="state.data.submission.debrief_place"
							target="_blank" rel="noopener noreferrer" class="underline">{{ state.data.submission.debrief_place }}</a>
						<template v-else>{{ state.data.submission.debrief_place }}</template>
					</div>
				</div>
			</div>

			<!-- Not sent yet -->
			<div v-else-if="state.data.open" class="space-y-5">
				<div v-if="state.data.self_rating" class="space-y-3">
					<div class="font-medium text-ink-gray-9">{{ __('About yourself') }}</div>
					<p class="text-sm text-ink-gray-6">
						{{ __('Answer the questions your contacts will answer about you. Your instructor sees your answers beside theirs.') }}
					</p>
					<FeedbackForm :questions="state.data.questions" :criteria="state.data.criteria"
						v-model:answers="answers" v-model:levels="levels" id-prefix="self" />
				</div>

				<div class="space-y-3">
					<div class="font-medium text-ink-gray-9">{{ __('Who will you ask?') }}</div>
					<div v-for="role in state.data.roles" :key="role.role_label" class="space-y-2">
						<div class="text-sm font-medium text-ink-gray-8">
							{{ role.role_label }}
							<span class="font-normal text-ink-gray-5">· {{ limitText(role) }}</span>
						</div>
						<p v-if="role.description" class="text-xs text-ink-gray-5">{{ role.description }}</p>
						<div v-for="(c, i) in draftFor(role.role_label)" :key="c.key" class="grid gap-2 md:grid-cols-[1fr,1fr,1fr,auto] items-end">
							<FormControl v-model="c.full_name" :label="__('Name')" />
							<FormControl v-model="c.email" type="email" :label="__('Email')" />
							<FormControl v-model="c.relation" :label="__('How you know them')" />
							<Button variant="ghost" :aria-label="__('Remove')" @click="removeDraft(c)">
								<X class="h-4 w-4" />
							</Button>
						</div>
						<Button v-if="draftFor(role.role_label).length < role.max_contacts" size="sm" variant="ghost"
							@click="addDraft(role.role_label)">
							<template #prefix><Plus class="h-4 w-4" /></template>
							{{ __('Add a person') }}
						</Button>
					</div>
				</div>
				<Button variant="solid" :loading="busy" @click="send">{{ __('Send requests') }}</Button>
			</div>
			<p v-else-if="!state.data.closes_on" class="text-sm text-ink-gray-5">
				{{ __('Your instructor has not yet set when feedback closes, so requests cannot be sent yet.') }}
			</p>
			<p v-else class="text-sm text-ink-gray-5">{{ __('Feedback for this activity has closed.') }}</p>
		</template>
		<p v-else-if="state.error" class="text-sm text-ink-gray-5">
			{{ state.error.messages?.[0] || __('This activity is not available.') }}
		</p>
	</div>
</template>

<script setup>
// A feedback-from-others activity inside a lesson (decisions/128): the student
// rates themselves when asked, names contacts by role and sees each one's status.
import { Badge, Button, FormControl, call, createResource, toast } from 'frappe-ui'
import { userLocale } from '@seminary/portal-shell'
import { computed, inject, reactive, ref, watch } from 'vue'
import { Plus, UsersRound, X } from 'lucide-vue-next'
import SafeHtml from '@/components/SafeHtml.vue'
import FeedbackForm from '@/components/FeedbackForm.vue'

const user = inject('$user')
const props = defineProps({
	activity: { type: String, required: true },
	courseName: { type: String, required: true },
})

const isStaff = computed(() => !!(user.data?.is_moderator || user.data?.is_evaluator || user.data?.is_instructor))
const busy = ref(false)
const editing = ref(null)
const adding = ref(null)
const edit = reactive({ full_name: '', email: '', relation: '' })
const answers = ref({})
const levels = ref({})
const drafts = ref([])
let nextKey = 1

const activityDoc = createResource({
	url: 'frappe.client.get_value',
	makeParams: () => ({ doctype: 'Feedback Activity', filters: { name: props.activity }, fieldname: ['title'] }),
	auto: true,
})
const gradeable = createResource({
	url: 'seminary.seminary.feedback_activities.gradeable',
	makeParams: () => ({ course: props.courseName, activity: props.activity }),
	auto: true,
})
const state = createResource({
	url: 'seminary.seminary.feedback_activities.my_state',
	makeParams: () => ({ course: props.courseName, activity: props.activity }),
	auto: !isStaff.value,
})

// One empty row for each contact a role needs at least.
watch(
	() => state.data,
	(data) => {
		if (!data?.roles || data.submission || drafts.value.length) return
		for (const role of data.roles) {
			for (let i = 0; i < Math.max(role.min_contacts, 1) && i < role.max_contacts; i++) addDraft(role.role_label)
		}
	},
)

const formatWhen = (value) => (value ? new Date(String(value).replace(' ', 'T')).toLocaleString(userLocale()) : '')
const formatDay = (d) => (d ? new Date(`${d}T00:00:00`).toLocaleDateString(userLocale()) : '')
const isLink = (value) => /^https?:\/\//i.test(value || '')
const limitText = (role) =>
	role.min_contacts === role.max_contacts
		? __('{0} needed').format(role.max_contacts)
		: role.min_contacts
			? __('{0} to {1}').format(role.min_contacts, role.max_contacts)
			: __('up to {0}').format(role.max_contacts)
const STATUS = {
	Requested: ['orange', () => __('Waiting')],
	Received: ['green', () => __('Answered')],
	Declined: ['red', () => __('Declined')],
	Expired: ['gray', () => __('Did not answer')],
}
const statusTheme = (s) => (STATUS[s] || ['gray'])[0]
const statusLabel = (s) => (STATUS[s] ? STATUS[s][1]() : __(s))
const debriefTitle = (mode) =>
	({ Written: __('Written feedback'), Call: __('Feedback call'), Meeting: __('Feedback meeting') })[mode] || mode

const requestsFor = (role) => (state.data?.requests || []).filter((r) => r.contact_role === role)
const draftFor = (role) => drafts.value.filter((c) => c.role === role)
const addDraft = (role) => drafts.value.push({ key: nextKey++, role, full_name: '', email: '', relation: '' })
const removeDraft = (c) => (drafts.value = drafts.value.filter((d) => d.key !== c.key))

const run = async (method, args, done) => {
	busy.value = true
	try {
		await call(method, args)
		done?.()
		state.reload()
	} catch (e) {
		toast.error(e.messages?.[0] || __('That could not be saved.'))
	} finally {
		busy.value = false
	}
}

const send = () =>
	run(
		'seminary.seminary.feedback_activities.send',
		{
			course: props.courseName,
			activity: props.activity,
			contacts: JSON.stringify(
				drafts.value
					.filter((c) => c.full_name || c.email)
					.map(({ role, full_name, email, relation }) => ({ role, full_name, email, relation })),
			),
			answers: JSON.stringify(answers.value),
			levels: JSON.stringify(levels.value),
		},
		() => toast.success(__('Your requests are on their way.')),
	)

const startEdit = (r) => {
	adding.value = null
	editing.value = r.name
	Object.assign(edit, { full_name: r.full_name, email: r.email, relation: r.relation || '' })
}
const startAdd = (role) => {
	editing.value = null
	adding.value = role
	Object.assign(edit, { full_name: '', email: '', relation: '' })
}
const saveEdit = (r) =>
	run('seminary.seminary.feedback_activities.change_contact', { request: r.name, ...edit }, () => (editing.value = null))
const saveAdd = (role) =>
	run(
		'seminary.seminary.feedback_activities.add_contact',
		{ submission: state.data.submission.name, role, ...edit },
		() => (adding.value = null),
	)
</script>
