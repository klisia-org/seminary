<template>
	<PageHeader>
		<template #title>
			<Breadcrumbs :items="breadcrumbs" />
		</template>
	</PageHeader>
	<div v-if="sub.data" class="md:w-11/12 md:mx-auto py-5 mx-5 grid gap-5 md:grid-cols-[1fr,22rem]">
		<div class="space-y-6 min-w-0">
			<div>
				<h2 class="text-xl font-semibold text-ink-gray-9">{{ sub.data.member_name }}</h2>
				<div class="text-sm text-ink-gray-5">
					{{ sub.data.title }} · {{ __('Requests sent {0}').format(formatWhen(sub.data.submitted_on)) }}
					<span v-if="sub.data.late" class="text-ink-red-3"> · {{ __('late') }}</span>
				</div>
				<div class="text-sm text-ink-gray-6 mt-1">
					{{ __('Feedback closes {0}').format(formatDay(sub.data.closes_on)) }}
					<span v-if="sub.data.closes_on_override"> · {{ __('extended for this student') }}</span>
				</div>
			</div>

			<!-- Levels side by side -->
			<div v-if="sub.data.criteria.length && (columns.length || sub.data.self_levels.length)" class="overflow-x-auto rounded border">
				<table class="w-full text-sm">
					<thead class="bg-surface-gray-2 text-left text-ink-gray-7">
						<tr>
							<th class="p-2">{{ __('Criterion') }}</th>
							<th v-if="sub.data.self_rating" class="p-2">{{ __('Self') }}</th>
							<th v-for="r in columns" :key="r.name" class="p-2">
								{{ r.full_name }}<span class="block text-xs font-normal text-ink-gray-5">{{ r.contact_role }}</span>
							</th>
						</tr>
					</thead>
					<tbody>
						<tr v-for="c in sub.data.criteria" :key="c.criterion_code" class="border-t">
							<td class="p-2 font-medium text-ink-gray-8">{{ c.title }}</td>
							<td v-if="sub.data.self_rating" class="p-2">{{ levelOf(sub.data.self_levels, c.criterion_code) }}</td>
							<td v-for="r in columns" :key="r.name" class="p-2">{{ levelOf(r.levels, c.criterion_code) }}</td>
						</tr>
					</tbody>
				</table>
			</div>

			<!-- Answers by question -->
			<div v-for="q in sub.data.questions" :key="q.question" class="space-y-2">
				<div class="font-medium text-ink-gray-9">{{ q.label }}</div>
				<div v-if="sub.data.self_rating" class="rounded-md bg-surface-blue-1 p-3 text-sm">
					<div class="text-xs font-medium text-ink-gray-6">{{ __('Self') }}</div>
					<div class="whitespace-pre-wrap text-ink-gray-8">{{ answerOf(sub.data.self_answers, q) || '—' }}</div>
				</div>
				<div v-for="r in columns" :key="r.name" class="rounded-md border p-3 text-sm">
					<div class="text-xs font-medium text-ink-gray-6">{{ r.full_name }} · {{ r.contact_role }}</div>
					<div class="whitespace-pre-wrap text-ink-gray-8">{{ answerOf(r.answers, q) || '—' }}</div>
				</div>
			</div>

			<!-- Contacts -->
			<div class="space-y-2">
				<div class="font-semibold text-ink-gray-9">{{ __('Contacts') }}</div>
				<div v-for="r in sub.data.requests" :key="r.name" class="rounded-md border p-3 text-sm space-y-1">
					<div class="flex flex-wrap items-center justify-between gap-2">
						<div>
							<span class="font-medium text-ink-gray-9">{{ r.full_name }}</span>
							<span class="text-ink-gray-5"> · {{ r.contact_role }} · {{ r.email }}</span>
							<span v-if="r.relation" class="text-ink-gray-5"> · {{ r.relation }}</span>
						</div>
						<Badge :theme="statusTheme(r.status)">{{ __(r.status) }}</Badge>
					</div>
					<div v-if="r.decline_reason" class="text-ink-gray-7">{{ __('Reason: {0}').format(r.decline_reason) }}</div>
					<div v-if="r.staff_note" class="whitespace-pre-wrap text-ink-gray-7">{{ r.staff_note }}</div>
					<div v-if="r.received_on" class="text-xs text-ink-gray-5">{{ __('Answered {0}').format(formatWhen(r.received_on)) }}</div>
					<div v-if="sub.data.may_grade && ['Requested', 'Declined', 'Expired'].includes(r.status)" class="flex flex-wrap gap-2 pt-1">
						<Button size="sm" @click="recording = r.name; note = ''">{{ __('Record feedback given another way') }}</Button>
						<Button v-if="['Requested', 'Expired'].includes(r.status)" size="sm" @click="act('resend', r)">{{ __('Send a new link') }}</Button>
						<Button v-if="r.status === 'Requested'" size="sm" variant="ghost" @click="act('cancel_request', r)">{{ __('Cancel') }}</Button>
					</div>
					<div v-if="recording === r.name" class="space-y-2 pt-2">
						<FormControl v-model="note" type="textarea" :label="__('What the contact said, by phone or on paper')" />
						<div class="flex gap-2">
							<Button size="sm" variant="solid" @click="act('record_received', r, { note })">{{ __('Save') }}</Button>
							<Button size="sm" @click="recording = null">{{ __('Cancel') }}</Button>
						</div>
					</div>
				</div>
			</div>
		</div>

		<div class="space-y-4">
			<div class="border rounded-lg p-5 space-y-3">
				<h3 class="text-lg font-semibold text-ink-gray-9">{{ __('Grade') }}</h3>
				<CompetencyActivityGrading submission-doctype="Feedback Activity Submission" :submission="submissionName"
					@mode="(m) => (gradeMode = m)" />
				<template v-if="gradeMode !== 'competency'">
					<FormControl v-if="sub.data.grading === 'Graded'" v-model="grade" type="number" min="0"
						:label="__('Grade (percentage)')" :disabled="!sub.data.may_grade" />
					<FormControl v-else-if="sub.data.grading === 'Complete/Incomplete'" v-model="completion" type="select"
						:label="__('Completion')" :disabled="!sub.data.may_grade" :options="[
							{ label: '', value: '' },
							{ label: __('Complete'), value: 'Complete' },
							{ label: __('Incomplete'), value: 'Incomplete' },
						]" />
					<p v-else class="text-sm text-ink-gray-6">{{ __('Not graded. Saving marks it done.') }}</p>
				</template>
				<div>
					<label for="fb-comments" class="block text-sm font-medium text-ink-gray-7 mb-1">{{ __('Comments to the student') }}</label>
					<textarea id="fb-comments" v-model="comments" rows="5" :disabled="!sub.data.may_grade"
						class="block w-full rounded-md border border-outline-gray-2 bg-surface-white text-sm" />
				</div>
				<Button v-if="sub.data.may_grade" variant="solid" class="w-full" :loading="saving" @click="saveGrade">{{ __('Save') }}</Button>
				<div v-if="sub.data.status === 'Graded'" class="text-xs text-ink-green-3">
					{{ sub.data.grading === 'Not graded' ? __('Done') : __('Graded') }}
				</div>
			</div>

			<div class="border rounded-lg p-5 space-y-3">
				<h3 class="text-lg font-semibold text-ink-gray-9">{{ __('Debrief') }}</h3>
				<p class="text-xs text-ink-gray-5">
					{{ __('How you give the feedback back. A call or meeting in the future shows on the student\'s schedule.') }}
				</p>
				<FormControl v-model="debrief.mode" type="select" :label="__('Given as')" :disabled="!sub.data.may_grade" :options="[
					{ label: '', value: '' },
					{ label: __('Written'), value: 'Written' },
					{ label: __('Call'), value: 'Call' },
					{ label: __('Meeting'), value: 'Meeting' },
				]" />
				<FormControl v-model="debrief.on" type="datetime-local" :label="__('Date')" :disabled="!sub.data.may_grade" />
				<FormControl v-model="debrief.place" :label="__('Place or link')" :disabled="!sub.data.may_grade" />
				<FormControl v-model="debrief.notes" type="textarea" :label="__('Private notes')" :disabled="!sub.data.may_grade"
					:description="__('For you and the student\'s evaluators. The student never sees these.')" />
				<Button v-if="sub.data.may_grade" class="w-full" :loading="savingDebrief" @click="saveDebrief">{{ __('Save debrief') }}</Button>
			</div>

			<div v-if="sub.data.may_grade" class="border rounded-lg p-5 space-y-3">
				<h3 class="text-lg font-semibold text-ink-gray-9">{{ __('More time') }}</h3>
				<FormControl v-model="extendTo" type="date" :label="__('Feedback closes for this student on')"
					:description="__('Open links move to this day. Leave blank to use the section\'s day.')" />
				<Button class="w-full" @click="extend">{{ __('Save') }}</Button>
			</div>
		</div>
	</div>
	<p v-else-if="sub.error" class="p-5 text-sm text-ink-gray-5">
		{{ sub.error.messages?.[0] || __('The submission could not be loaded.') }}
	</p>
</template>

<script setup>
// One student's feedback from others, for the instructor (decisions/128 §5, §6).
import PageHeader from '@/components/PageHeader.vue'
import { Badge, Breadcrumbs, Button, FormControl, call, createResource, toast } from 'frappe-ui'
import { userLocale } from '@seminary/portal-shell'
import { computed, reactive, ref } from 'vue'
import CompetencyActivityGrading from '@/components/CompetencyActivityGrading.vue'

const props = defineProps({
	courseName: { type: String, required: true },
	activityID: { type: String, required: true },
	submissionName: { type: String, required: true },
})

const grade = ref(null)
const completion = ref('')
const comments = ref('')
const gradeMode = ref(null)
const saving = ref(false)
const savingDebrief = ref(false)
const recording = ref(null)
const note = ref('')
const extendTo = ref('')
const debrief = reactive({ mode: '', on: '', place: '', notes: '' })

const toLocalInput = (v) => (v ? String(v).replace(' ', 'T').slice(0, 16) : '')

const sub = createResource({
	url: 'seminary.seminary.feedback_activities.get_submission',
	makeParams: () => ({ submission: props.submissionName }),
	auto: true,
	onSuccess(d) {
		grade.value = d.grade
		completion.value = d.completion || ''
		comments.value = d.comments || ''
		Object.assign(debrief, {
			mode: d.debrief_mode || '',
			on: toLocalInput(d.debrief_on),
			place: d.debrief_place || '',
			notes: d.debrief_notes || '',
		})
		extendTo.value = d.closes_on_override || ''
	},
})

// Contacts who answered, in the order they were asked.
const columns = computed(() => (sub.data?.requests || []).filter((r) => r.status === 'Received'))
const levelOf = (rows, code) => (rows || []).find((l) => l.criterion_code === code)?.level || '—'
const answerOf = (rows, q) => {
	const a = (rows || []).find((x) => x.question === q.question)
	if (!a) return ''
	if (q.answer_type === 'Check') return a.answer === '1' ? __('Yes') : a.answer === '0' ? __('No') : ''
	return a.answer
}
const statusTheme = (s) => ({ Requested: 'orange', Received: 'green', Declined: 'red' })[s] || 'gray'
const formatWhen = (value) => (value ? new Date(String(value).replace(' ', 'T')).toLocaleString(userLocale()) : '')
const formatDay = (d) => (d ? new Date(`${d}T00:00:00`).toLocaleDateString(userLocale()) : '')

const saveGrade = async () => {
	saving.value = true
	try {
		await call('seminary.seminary.feedback_activities.save_grade', {
			submission: props.submissionName,
			grade: grade.value,
			completion: completion.value,
			comments: comments.value,
		})
		toast.success(__('Saved'))
		sub.reload()
	} catch (e) {
		toast.error(e.messages?.[0] || __('The grade could not be saved.'))
	} finally {
		saving.value = false
	}
}

const saveDebrief = async () => {
	savingDebrief.value = true
	try {
		await call('seminary.seminary.feedback_activities.save_debrief', {
			submission: props.submissionName,
			mode: debrief.mode,
			on: debrief.on ? debrief.on.replace('T', ' ') : '',
			place: debrief.place,
			notes: debrief.notes,
		})
		toast.success(__('Saved'))
		sub.reload()
	} catch (e) {
		toast.error(e.messages?.[0] || __('The debrief could not be saved.'))
	} finally {
		savingDebrief.value = false
	}
}

const act = async (method, r, extra = {}) => {
	try {
		await call(`seminary.seminary.feedback_activities.${method}`, { request: r.name, ...extra })
		recording.value = null
		sub.reload()
	} catch (e) {
		toast.error(e.messages?.[0] || __('That could not be done.'))
	}
}

const extend = async () => {
	try {
		await call('seminary.seminary.feedback_activities.extend_close', {
			submission: props.submissionName,
			closes_on_date: extendTo.value || '',
		})
		toast.success(__('Saved'))
		sub.reload()
	} catch (e) {
		toast.error(e.messages?.[0] || __('That could not be saved.'))
	}
}

const breadcrumbs = computed(() => [
	{ label: __('Gradebook'), route: { name: 'Gradebook', params: { courseName: props.courseName } } },
	{
		label: sub.data?.title || __('Feedback from Others'),
		route: { name: 'FeedbackActivitySubmissionCS', params: { courseName: props.courseName, activityID: props.activityID } },
	},
	{
		label: sub.data?.member_name || '',
		route: {
			name: 'FeedbackActivitySubmission',
			params: { courseName: props.courseName, activityID: props.activityID, submissionName: props.submissionName },
		},
	},
])
</script>
