<template>
	<PageHeader>
		<template #title>
			<Breadcrumbs :items="breadcrumbs" />
		</template>
	</PageHeader>
	<div class="md:w-3/4 md:mx-auto py-5 mx-5 space-y-4">
		<div>
			<h2 class="text-xl font-semibold text-ink-gray-9">{{ summary.data?.title || __('Feedback from Others') }}</h2>
			<div class="text-sm text-ink-gray-5">
				<span v-if="dueDate.data">{{ __('Contacts named by {0}').format(formatWhen(dueDate.data)) }} · </span>
				<span v-if="summary.data?.closes_on">{{ __('Feedback closes {0}').format(formatDay(summary.data.closes_on)) }}</span>
				<span v-else-if="summary.data" class="text-ink-amber-3">
					{{ __('Set when feedback closes in the Course Assessment, or students cannot send requests.') }}
				</span>
			</div>
		</div>
		<div v-if="summary.data" class="overflow-x-auto rounded border">
			<table class="w-full text-sm">
				<thead class="bg-surface-gray-2 text-left text-ink-gray-7">
					<tr>
						<th class="p-2">{{ __('Student') }}</th>
						<th class="p-2">{{ __('Sent') }}</th>
						<th v-for="role in summary.data.roles" :key="role.role_label" class="p-2">
							{{ role.role_label }}
						</th>
						<th class="p-2">{{ __('Debrief') }}</th>
						<th class="p-2">{{ __('Status') }}</th>
						<th v-if="summary.data.grading !== 'Not graded'" class="p-2 text-right">{{ __('Grade') }}</th>
					</tr>
				</thead>
				<tbody>
					<tr v-for="row in summary.data.students" :key="row.student" class="border-t"
						:class="row.submission ? 'cursor-pointer hover:bg-surface-gray-1' : ''" @click="open(row)">
						<td class="p-2">{{ row.student_name }}</td>
						<td class="p-2">
							<span v-if="row.submitted_on" :class="row.late ? 'text-ink-red-3' : ''">
								{{ formatWhen(row.submitted_on) }}<template v-if="row.late"> · {{ __('late') }}</template>
							</span>
							<Badge v-else theme="orange">{{ __('Not sent') }}</Badge>
						</td>
						<td v-for="r in row.roles" :key="r.role" class="p-2"
							:class="row.submission && r.received < r.min ? 'text-ink-amber-3' : 'text-ink-gray-8'">
							<template v-if="row.submission">
								{{ __('{0} of {1} answered').format(r.received, r.named) }}
								<span v-if="r.received < r.min" class="block text-xs">{{ __('{0} needed').format(r.min) }}</span>
							</template>
						</td>
						<td class="p-2">{{ row.debrief_mode ? __(row.debrief_mode) : '' }}</td>
						<td class="p-2">
							<Badge v-if="row.status" :theme="row.status === 'Graded' ? 'green' : 'gray'">
								{{ row.status === 'Graded' && summary.data.grading === 'Not graded' ? __('Done') : __(row.status) }}
							</Badge>
						</td>
						<td v-if="summary.data.grading !== 'Not graded'" class="p-2 text-right">
							<template v-if="row.status === 'Graded'">{{ row.grade ?? __(row.completion || '') }}</template>
						</td>
					</tr>
				</tbody>
			</table>
		</div>
		<p v-else-if="summary.error" class="text-sm text-ink-gray-5">
			{{ summary.error.messages?.[0] || __('The submissions could not be loaded.') }}
		</p>
	</div>
</template>

<script setup>
// Each student's contacts against the role minimums (decisions/128 §5).
import PageHeader from '@/components/PageHeader.vue'
import { Badge, Breadcrumbs, createResource } from 'frappe-ui'
import { userLocale } from '@seminary/portal-shell'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const props = defineProps({
	courseName: { type: String, required: true },
	activityID: { type: String, required: true },
})

const summary = createResource({
	url: 'seminary.seminary.feedback_activities.section_summary',
	makeParams: () => ({ course: props.courseName, activity: props.activityID }),
	auto: true,
})
const dueDate = createResource({
	url: 'seminary.seminary.utils.get_assessment_due_date',
	makeParams: () => ({ course: props.courseName, activity_type: 'feedback', activity_id: props.activityID }),
	auto: true,
	onError: () => {},
})
const formatWhen = (value) => (value ? new Date(String(value).replace(' ', 'T')).toLocaleString(userLocale()) : '')
const formatDay = (d) => (d ? new Date(`${d}T00:00:00`).toLocaleDateString(userLocale()) : '')

const open = (row) => {
	if (!row.submission) return
	router.push({
		name: 'FeedbackActivitySubmission',
		params: { courseName: props.courseName, activityID: props.activityID, submissionName: row.submission },
	})
}

const breadcrumbs = computed(() => [
	{ label: __('Gradebook'), route: { name: 'Gradebook', params: { courseName: props.courseName } } },
	{
		label: summary.data?.title || __('Feedback from Others'),
		route: { name: 'FeedbackActivitySubmissionCS', params: { courseName: props.courseName, activityID: props.activityID } },
	},
])
</script>
