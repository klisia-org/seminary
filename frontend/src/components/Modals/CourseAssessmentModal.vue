<template>
  <Dialog
    v-model="show"
    :options="dialogOptions"
    :disableOutsideClickToClose="true"
  >
    <template #body-content>
      <div class="course-assessment-dialog space-y-4 text-base max-h-[70vh] overflow-y-auto">
        <FormControl
          v-model="criteria.title"
          :label="__('Title')"
          class="mb-4"
          :required="true"
        />
        <Link
          v-model="criteria.assesscriteria_scac"
          :label="__('Assessment Criteria')"
          class="mb-4"
          doctype="Assessment Criteria"
          :required="true"
        />
        <p> {{ criteria.type }}</p>
        <Link
          v-if="criteria.type === 'Quiz'"
          v-model="criteria.quiz"
          doctype="Quiz"
          :label="__('Select a Quiz')"
          :filters="{ course: course?.data?.course }"
          :onCreate="(value, close) => redirectToQuiz(value, close)"
        />
        <Link
          v-else-if="criteria.type === 'Exam'"
          v-model="criteria.exam"
          doctype="Exam Activity"
          :label="__('Select an Exam')"
          :filters="{ course: course?.data?.course }"
          :onCreate="(value, close) => redirectToExam(value, close)"
        />
        <Link
          v-else-if="criteria.type === 'Assignment'"
          v-model="criteria.assignment"
          doctype="Assignment Activity"
          :label="__('Select an Assignment')"
          :filters="{ course: course?.data?.course }"
          :onCreate="(value, close) => redirectToAssignment(value, close)"
        />
        <Link
          v-else-if="criteria.type === 'Discussion'"
          v-model="criteria.discussion"
          doctype="Discussion Activity"
          :label="__('Select a Discussion Activity')"
          :filters="{ course: course?.data?.course }"
          :onCreate="(value, close) => redirectToDiscussion(value, close)"
        />
        <Link
          v-else-if="criteria.type === 'Oral'"
          v-model="criteria.oral"
          doctype="Oral Activity"
          :label="__('Select an Oral Activity')"
          :filters="{ course: course?.data?.course }"
          :onCreate="(value, close) => redirectToOral(value, close)"
        />
        <template v-else-if="criteria.type === 'Feedback'">
          <Link
            v-model="criteria.feedback"
            doctype="Feedback Activity"
            :label="__('Select a Feedback Activity')"
            :filters="{ course: course?.data?.course }"
            :onCreate="(value, close) => redirectToFeedback(value, close)"
          />
          <FormControl
            type="date"
            v-model="criteria.feedback_closes_on"
            class="mt-4"
            :label="__('Feedback closes')"
            :description="__('Contacts can answer until the end of this day. Students cannot send requests until it is set.')"
          />
        </template>
        <template v-else>
          <p>Offline</p>
        </template>
        <template v-if="weightsApply">
        <FormControl
          v-model="criteria.weight_scac"
          :label="categories.length ? __('% of category (0 shares what the others leave)') : __('Weight')"
          class="mb-4"
          :required="!criteria.extracredit_scac && !categories.length"
          :disabled="!!criteria.extracredit_scac"
          maxlength="10"
        />
        <FormControl
          v-if="categories.length && !criteria.extracredit_scac"
          type="select"
          v-model="criteria.category_code"
          :label="__('Category')"
          class="mb-4"
          :options="[{ label: __('Choose a category'), value: '' }, ...categories.map((c) => ({ label: c.title, value: c.category_code }))]"
        />
        <div class="flex items-center gap-2 mb-4 pl-1">
          <input
            type="checkbox"
            id="extracredit_scac"
            :checked="criteria.extracredit_scac"
            @change="toggleExtraCredit($event.target.checked)"
            class="h-4 w-4 rounded border-outline-gray-2 bg-surface-white text-ink-blue-2 focus:ring-outline-blue-1 focus:ring-offset-1"
          />
          <label for="extracredit_scac" class="text-sm font-medium text-ink-gray-7">
            {{ __('Is extra-credit?') }}
          </label>
        </div>
        <FormControl
          v-if="criteria.extracredit_scac"
          v-model="criteria.fudgepoints_scac"
          :label="__('Max extra-credit points possible')"
          class="mb-4"
          :required="true"
          type="number"
        />
        </template>
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { createResource, Dialog, FormControl, toast } from 'frappe-ui'
import { computed, reactive, watch } from 'vue'
import { useRouter } from 'vue-router'
import Link from '@/components/Controls/Link.vue'
import { examStore } from '@/stores/exam'
import { getCsrfToken } from '../../utils/csrf'

const show = defineModel()
const modalcriteria = defineModel('modalcriteria')
const emit = defineEmits(['assessment-saved'])

const router = useRouter()

const props = defineProps({
  courseName: {
    type: String,
    required: true,
  },
  // False on a competency section, which has no weights or extra credit.
  weightsApply: {
    type: Boolean,
    default: true,
  },
  // The section's saved categories (decisions/096); empty when it has none.
  categories: {
    type: Array,
    default: () => [],
  },
})

const defaultCriteriaState = () => ({
  title: '',
  assesscriteria_scac: '',
  type: '',
  weight_scac: '',
  quiz: '',
  exam: '',
  assignment: '',
  discussion: '',
  oral: '',
  feedback: '',
  feedback_closes_on: '',
  extracredit_scac: 0,
  fudgepoints_scac: '',
  category_code: '',
  parent: props.courseName,
  parenttype: 'Course Schedule',
  parentfield: 'courseassescrit_sc',
})

const criteria = reactive(defaultCriteriaState())

const resetCriteria = () => {
  Object.assign(criteria, defaultCriteriaState())
}

const syncCriteriaToParent = () => {
  if (modalcriteria?.value) {
    Object.assign(modalcriteria.value, criteria)
  }
}

watch(
  () => criteria,
  () => {
    syncCriteriaToParent()
  },
  { deep: true }
)

const course = createResource({
  url: 'seminary.seminary.utils.get_course_details',
  cache: ['course', props.courseName],
  params: {
    course: props.courseName,
  },
  auto: true,
})

const fetchType = async () => {
  if (!criteria.assesscriteria_scac) {
    criteria.type = ''
    return
  }
  try {
    const response = await fetch(
      `/api/resource/Assessment Criteria/${criteria.assesscriteria_scac}`
    )
    const data = await response.json()
    const resolvedType = data?.data?.type || ''
    criteria.type = resolvedType
    if (resolvedType !== 'Quiz') {
      criteria.quiz = ''
    }
    if (resolvedType !== 'Exam') {
      criteria.exam = ''
    }
    if (resolvedType !== 'Assignment') {
      criteria.assignment = ''
    }
    if (resolvedType !== 'Discussion') {
      criteria.discussion = ''
    }
    if (resolvedType !== 'Oral') {
      criteria.oral = ''
    }
    if (resolvedType !== 'Feedback') {
      criteria.feedback = ''
    }
  } catch (error) {
    console.error('Error fetching type:', error)
  }
}

watch(
  () => criteria.assesscriteria_scac,
  (value) => {
    if (!value) {
      criteria.type = ''
      criteria.quiz = ''
      criteria.exam = ''
      criteria.assignment = ''
      criteria.discussion = ''
      criteria.oral = ''
      criteria.feedback = ''
      return
    }
    fetchType()
  }
)

const redirectToExam = (value, close) => {
  examStore.setPrefillData({
    title: criteria.title,
    course: course?.data?.course,
  })
  router.push({
    name: 'ExamForm',
    params: { examID: 'new' },
  })
  close()
}

const redirectToQuiz = (value, close) => {
  examStore.setPrefillData({
    title: criteria.title,
    course: course?.data?.course,
  })
  router.push({
    name: 'QuizForm',
    params: { quizID: 'new' },
  })
  close()
}

const redirectToAssignment = (value, close) => {
  examStore.setPrefillData({
    title: criteria.title,
    course: course?.data?.course,
  })
  router.push({
    name: 'AssignmentForm',
    params: { assignmentID: 'new' },
  })
  close()
}

const redirectToDiscussion = (value, close) => {
  examStore.setPrefillData({
    title: criteria.title,
    course: course?.data?.course,
  })
  router.push({
    name: 'DiscussionActivityForm',
    params: { discussionID: 'new' },
  })
  close()
}

const redirectToOral = (value, close) => {
  examStore.setPrefillData({
    title: criteria.title,
    course: course?.data?.course,
  })
  router.push({
    name: 'OralActivityForm',
    params: { activityID: 'new' },
  })
  close()
}

const redirectToFeedback = (value, close) => {
  examStore.setPrefillData({
    title: criteria.title,
    course: course?.data?.course,
  })
  router.push({
    name: 'FeedbackActivityForm',
    params: { activityID: 'new' },
  })
  close()
}

const toggleExtraCredit = (checked) => {
  criteria.extracredit_scac = checked ? 1 : 0
  if (checked) {
    criteria.weight_scac = ''
  } else {
    criteria.fudgepoints_scac = ''
  }
}



const insertCriteria = async (close) => {
  try {
    const response = await fetch(
      '/api/method/seminary.seminary.api.insert_cs_assessment',
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Frappe-CSRF-Token': getCsrfToken(),
        },
        body: JSON.stringify({ criteria }),
      }
    )
    const payload = await response.json().catch(() => ({}))
    if (!response.ok) {
      const message =
        payload?._server_messages
          ? JSON.parse(payload._server_messages)
              .map((m) => {
                try {
                  return JSON.parse(m).message
                } catch {
                  return m
                }
              })
              .join('\n')
          : payload?.exception || payload?.message || `HTTP ${response.status}`
      throw new Error(message)
    }
    toast.success(__('Course Assessment added successfully'))
    emit('assessment-saved')
    show.value = false
    resetCriteria()
    close()
  } catch (error) {
    console.error('Error:', error)
    toast.error(error?.message || String(error))
  }
}

const handleCancel = (close) => {
  show.value = false
  resetCriteria()
  syncCriteriaToParent()
  close?.()
}

watch(show, (value) => {
  if (value) {
    resetCriteria()
    syncCriteriaToParent()
  } else {
    resetCriteria()
    syncCriteriaToParent()
  }
})

const dialogOptions = computed(() => ({
  title: __('Add Course Assessment'),
  size: 'lg',
  actions: [
    {
      label: __('Create'),
      variant: 'solid',
      onClick: (close) => insertCriteria(close),
    },
    {
      label: __('Cancel'),
      variant: 'text',
      onClick: (close) => handleCancel(close),
    },
  ],
}))
</script>

<style>
.course-assessment-dialog input[type='number']::-webkit-inner-spin-button,
.course-assessment-dialog input[type='number']::-webkit-outer-spin-button {
  -webkit-appearance: none;
  margin: 0;
}

.course-assessment-dialog input[type='number'] {
  appearance: textfield;
  -moz-appearance: textfield;
}
</style>
