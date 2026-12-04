<template>
	<PageHeader>
		<template #title>
			<Breadcrumbs :items="breadcrumbs" />
		</template>
		<template #actions>
			<div class="space-x-2">
				<Button v-if="showBackToLesson" variant="outline" @click="backToLesson()">
					{{ __('Back to lesson') }}
				</Button>
				<Button variant="solid" :loading="saving" @click="submitActivity()">
					{{ __('Save') }}
				</Button>
			</div>
		</template>
	</PageHeader>
	<div class="w-3/4 mx-auto py-5 space-y-8">
		<div class="space-y-4">
			<div class="font-semibold">{{ __('Details') }}</div>
			<FormControl v-model="activity.title" :label="activityDetails.data?.title
				? __('Title')
				: __('Enter a title and save the activity to proceed')" :required="true" />
			<Link v-model="activity.course" doctype="Course"
				:label="__('Course where this activity will be used - you may reuse it in other scheduled courses')"
				:placeholder="__('Select a course')" :required="true" />
			<FormControl v-model="activity.grading" type="select" :label="__('Grading')" :options="[
				{ label: __('Graded'), value: 'Graded' },
				{ label: __('Complete or incomplete'), value: 'Complete/Incomplete' },
				{ label: __('Not graded: does not count toward the course grade'), value: 'Not graded' },
			]" />
			<FormControl v-model="activity.self_rating" type="checkbox"
				:label="__('Students answer the same questions about themselves before naming contacts')" />
		</div>

		<div>
			<div id="fb-instructions-label" class="block font-semibold text-ink-gray-7 mb-2">
				{{ __('Instructions for the student') }}
			</div>
			<RichTextEditor :teleport="false" id="fb-instructions" labelledby="fb-instructions-label"
				:content="activity.instructions || ''" @change="(val) => (activity.instructions = val)"
				:placeholder="__('Who should students ask, and why?')" />
			<ContentIssues ref="instructionsChecker" class="mt-2" :issues="instructionsIssues"
				:actionLabel="__('Save anyway')" />
		</div>
		<FormControl v-model="activity.contact_intro" type="textarea" :label="__('Message to contacts')"
			:description="__('Shown at the top of the page each contact opens. Contacts are told their answers go to the instructor, not to the student.')" />

		<div class="space-y-3">
			<div class="font-semibold">{{ __('Contacts') }}</div>
			<p class="text-sm text-ink-gray-6">{{ __('Who each student asks, and how many of each.') }}</p>
			<div v-for="(r, i) in activity.contact_roles" :key="i"
				class="grid gap-2 md:grid-cols-[2fr,3fr,6rem,6rem,auto] items-end">
				<FormControl v-model="r.role_label" :label="__('Role')" :placeholder="__('Ministry supervisor')" />
				<FormControl v-model="r.description" :label="__('Description')" />
				<FormControl v-model.number="r.min_contacts" type="number" min="0" :label="__('At least')" />
				<FormControl v-model.number="r.max_contacts" type="number" min="1" :label="__('At most')" />
				<Button variant="ghost" :aria-label="__('Remove')" @click="activity.contact_roles.splice(i, 1)">
					<X class="h-4 w-4" />
				</Button>
			</div>
			<Button size="sm" @click="activity.contact_roles.push({ role_label: '', description: '', min_contacts: 1, max_contacts: 1 })">
				<template #prefix><Plus class="h-4 w-4" /></template>
				{{ __('Add a role') }}
			</Button>
		</div>

		<div class="space-y-3">
			<div class="font-semibold">{{ __('Questions') }}</div>
			<p class="text-sm text-ink-gray-6">
				{{ __('What contacts answer about the student. Questions come from the school\'s shared list of feedback questions.') }}
			</p>
			<div v-for="(q, i) in activity.questions" :key="q.question"
				class="flex flex-wrap items-center gap-3 rounded-md border p-2 text-sm">
				<span class="flex-1 min-w-[12rem] text-ink-gray-8">{{ questionLabel(q.question) }}</span>
				<FormControl type="checkbox" :label="__('Required')" v-model="q.required" />
				<Button variant="ghost" size="sm" :aria-label="__('Move up')" :disabled="i === 0" @click="move(i, -1)">
					<ChevronUp class="h-4 w-4" />
				</Button>
				<Button variant="ghost" size="sm" :aria-label="__('Move down')" :disabled="i === activity.questions.length - 1"
					@click="move(i, 1)">
					<ChevronDown class="h-4 w-4" />
				</Button>
				<Button variant="ghost" size="sm" :aria-label="__('Remove')" @click="activity.questions.splice(i, 1)">
					<X class="h-4 w-4" />
				</Button>
			</div>
			<div class="flex flex-wrap items-end gap-2">
				<FormControl class="min-w-[20rem]" type="select" v-model="picked" :label="__('Add a question')"
					:options="[{ label: '', value: '' }, ...availableQuestions]" />
				<Button :disabled="!picked" @click="addPicked">{{ __('Add') }}</Button>
				<Button variant="ghost" @click="showNew = !showNew">{{ __('Write a new question') }}</Button>
			</div>
			<div v-if="showNew" class="rounded-md border p-3 space-y-3">
				<FormControl v-model="newQ.question" :label="__('Question')" />
				<FormControl v-model="newQ.answer_type" type="select" :label="__('Answer type')" :options="answerTypes" />
				<FormControl v-if="newQ.answer_type === 'Select'" v-model="newQ.options" type="textarea"
					:label="__('Choices')" :description="__('One choice per line.')" />
				<FormControl v-model="newQ.group_label" :label="__('Group heading')"
					:description="__('Questions with the same heading are shown together.')" />
				<FormControl v-model="newQ.help_text" :label="__('Help text')" />
				<Button variant="solid" :loading="creating" @click="createQuestion">{{ __('Add to the list and to this activity') }}</Button>
			</div>
		</div>

		<RubricEditor v-if="activityDetails.data?.name" activity-doctype="Feedback Activity"
			:activity="activityDetails.data.name" />
		<p v-if="activityDetails.data?.name" class="text-sm text-ink-gray-5">
			{{ __('With a rubric, contacts choose a level for each criterion. Points are not shown to them.') }}
		</p>
	</div>
</template>
<script setup>
// Create and edit a feedback-from-others activity (decisions/128 §1).
import PageHeader from '@/components/PageHeader.vue'
import ContentIssues from '@/components/ContentIssues.vue'
import { useContentCheck } from '@/composables/useContentCheck'
import { Breadcrumbs, createResource, call, FormControl, Button, toast } from 'frappe-ui'
import { computed, reactive, ref, onMounted, inject, onBeforeUnmount, watch } from 'vue'
import { ChevronDown, ChevronUp, Plus, X } from 'lucide-vue-next'
import { updateDocumentTitle } from '@/utils'
import { useRouter } from 'vue-router'
import Link from '@/components/Controls/Link.vue'
import RichTextEditor from '@/components/RichTextEditor.vue'
import RubricEditor from '@/components/RubricEditor.vue'
import { examStore } from '@/stores/exam'
import { useActivityReturn } from '@/composables/useActivityReturn'

const user = inject('$user')
const router = useRouter()
const { showBackToLesson, backToLesson } = useActivityReturn(() => activityDetails.data?.name)

const props = defineProps({
	activityID: { type: String, required: false },
})

const activity = reactive({
	title: '',
	course: '',
	grading: 'Graded',
	self_rating: false,
	instructions: '',
	contact_intro: '',
	contact_roles: [{ role_label: '', description: '', min_contacts: 1, max_contacts: 1 }],
	questions: [],
})
const saving = ref(false)
const picked = ref('')
const showNew = ref(false)
const creating = ref(false)
const newQ = reactive({ question: '', answer_type: 'Long text', options: '', group_label: '', help_text: '' })
const answerTypes = [
	{ label: __('Short text'), value: 'Short text' },
	{ label: __('Long text'), value: 'Long text' },
	{ label: __('Choice'), value: 'Select' },
	{ label: __('Yes or no'), value: 'Check' },
	{ label: __('Number'), value: 'Number' },
	{ label: __('Date'), value: 'Date' },
]

const pool = createResource({ url: 'seminary.seminary.feedback_activities.feedback_questions', auto: true })
const questionLabel = (name) => pool.data?.find((q) => q.name === name)?.question || name
const availableQuestions = computed(() =>
	(pool.data || [])
		.filter((q) => !activity.questions.some((r) => r.question === q.name))
		.map((q) => ({ label: q.group_label ? `${q.group_label}: ${q.question}` : q.question, value: q.name })),
)
const addPicked = () => {
	if (!picked.value) return
	activity.questions.push({ question: picked.value, required: false })
	picked.value = ''
}
const move = (i, step) => {
	const rows = activity.questions
	;[rows[i], rows[i + step]] = [rows[i + step], rows[i]]
}
const createQuestion = async () => {
	creating.value = true
	try {
		const q = await call('seminary.seminary.feedback_activities.create_question', { ...newQ })
		await pool.reload()
		activity.questions.push({ question: q.name, required: false })
		Object.assign(newQ, { question: '', answer_type: 'Long text', options: '', group_label: '', help_text: '' })
		showNew.value = false
	} catch (e) {
		toast.error(e.messages?.[0] || __('The question could not be added.'))
	} finally {
		creating.value = false
	}
}

onMounted(() => {
	if (props.activityID == 'new' && !user.data?.is_moderator && !user.data?.is_instructor) {
		router.push({ name: 'Courses' })
	}
	if (props.activityID !== 'new') {
		activityDetails.reload()
	} else {
		if (examStore.prefillData.course) activity.course = examStore.prefillData.course
		if (examStore.prefillData.title) activity.title = examStore.prefillData.title
		examStore.clearPrefillData()
	}
	window.addEventListener('keydown', keyboardShortcut)
})

const keyboardShortcut = (e) => {
	if (e.key === 's' && (e.ctrlKey || e.metaKey)) {
		submitActivity()
		e.preventDefault()
	}
}
onBeforeUnmount(() => window.removeEventListener('keydown', keyboardShortcut))

watch(
	() => props.activityID !== 'new',
	(isSaved) => {
		if (isSaved) activityDetails.reload()
	},
)

const activityDetails = createResource({
	url: 'frappe.client.get',
	makeParams: () => ({ doctype: 'Feedback Activity', name: props.activityID }),
	auto: false,
	onSuccess(data) {
		for (const key of ['title', 'course', 'grading', 'instructions', 'contact_intro']) activity[key] = data[key] || ''
		activity.self_rating = !!data.self_rating
		activity.contact_roles = (data.contact_roles || []).map((r) => ({
			role_label: r.role_label,
			description: r.description || '',
			min_contacts: r.min_contacts,
			max_contacts: r.max_contacts,
		}))
		activity.questions = (data.questions || []).map((r) => ({ question: r.question, required: !!r.required }))
	},
})

const payload = () => ({
	...activity,
	self_rating: activity.self_rating ? 1 : 0,
	contact_roles: activity.contact_roles.filter((r) => (r.role_label || '').trim()),
	questions: activity.questions.map((r) => ({ question: r.question, required: r.required ? 1 : 0 })),
})

// The accessibility checker on the instructions students read (102 §7).
const {
	checker: instructionsChecker,
	issues: instructionsIssues,
	confirmSave: confirmInstructions,
} = useContentCheck(() => activity.instructions)

const submitActivity = async () => {
	if (!(await confirmInstructions())) return
	saving.value = true
	try {
		if (activityDetails.data?.name) {
			await call('frappe.client.set_value', {
				doctype: 'Feedback Activity',
				name: activityDetails.data.name,
				fieldname: payload(),
			})
			toast.success(__('Feedback activity updated'))
			activityDetails.reload()
		} else {
			const data = await call('frappe.client.insert', { doc: { doctype: 'Feedback Activity', ...payload() } })
			toast.success(__('Feedback activity created'))
			router.replace({ name: 'FeedbackActivityForm', params: { activityID: data.name } })
		}
	} catch (err) {
		toast.error(err.messages?.[0] || __('The activity could not be saved.'))
	} finally {
		saving.value = false
	}
}

const breadcrumbs = computed(() => [
	{ label: __('Feedback Activities'), route: { name: 'FeedbackActivities' } },
	{
		label: props.activityID === 'new' ? __('New Feedback Activity') : activity.title,
		route: { name: 'FeedbackActivityForm', params: { activityID: props.activityID } },
	},
])

updateDocumentTitle(
	computed(() => ({
		title: props.activityID == 'new' ? __('New Feedback Activity') : activity.title,
		description: __('Form to create and edit feedback-from-others activities'),
	})),
)
</script>
