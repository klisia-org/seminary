<template>
  <div class="gradebook">
    <PageHeader>
    	<template #title>
    		<Breadcrumbs class="h-7" :items="breadcrumbs" />
    	</template>
    </PageHeader>
    <h1 class="text-2xl font-bold mt-5 mb-4 ml-5">{{ __('Gradebook for') }} {{ course?.data?.course }}</h1>
    <!-- A competency section has no weighted total, so a students-x-assessments
         grid of numbers says nothing true about it (ADR 065 section 11d). -->
    <div v-if="isCbe" class="mx-5 my-8 max-w-xl">
      <h2 class="text-xl font-bold text-ink-gray-8">{{ __('This course is graded by competency') }}</h2>
      <p class="mt-2 text-sm text-ink-gray-6">
        {{ __('Its assessments record levels against dimensions, not scores out of a hundred, so they do not fit this grid.') }}
      </p>
      <router-link :to="{ name: 'CompetencyGradebook', params: { courseName: props.courseName } }">
        <Button variant="solid" class="mt-4">{{ __('Open Competency Assessment') }}</Button>
      </router-link>
    </div>
    <template v-else>
    <div v-if="isFinalized" class="mx-5 mb-4 rounded-md bg-surface-blue-1 px-4 py-3 text-sm text-ink-blue-3">
      {{ finalizedMessage }}
    </div>
    <div class="flex items-center gap-2 mb-4 ml-5">
      <Button v-if="hasUnsavedChanges && (!isFinalized || hasOpenIncompletes)" variant="solid" @click="saveAllChanges">
        <template #prefix>
          <Save class="h-4 w-4" />
        </template>
        {{ __('Save All Changes') }} ({{ Object.keys(changedCells).length }})
      </Button>
      <span v-if="hasUnsavedChanges && (!isFinalized || hasOpenIncompletes)" class="text-sm text-ink-gray-5">
        {{ __('or press Ctrl+S') }}
      </span>
      <Button
        v-if="canSendGrades"
        variant="solid"
        theme="blue"
        :disabled="hasNullGrades || hasUnsavedChanges || sendingGrades"
        @click="sendGrades"
      >
        <template #prefix>
          <Send class="h-4 w-4" />
        </template>
        {{ __('Send Grades') }}
      </Button>
      <span v-if="canSendGrades && hasNullGrades" class="text-sm text-ink-gray-6">
        {{ __('Fill in all grades before sending.') }}
      </span>
      <span v-else-if="canSendGrades && hasUnsavedChanges" class="text-sm text-ink-gray-6">
        {{ __('Save changes before sending.') }}
      </span>
    </div>
    <!-- Open-ended sections only (ADR 065 section 7a): a dated section is always
         finalized for the whole class at once, so the control is absent rather
         than disabled there. -->
    <div v-if="canSendSelected" class="flex flex-wrap items-center gap-2 mb-4 ml-5">
      <Button variant="solid" theme="blue" :disabled="!selectedRosters.length || hasUnsavedChanges || sendingSelected"
        :loading="sendingSelected" @click="sendSelected">
        <template #prefix>
          <Send class="h-4 w-4" />
        </template>
        {{ __('Send Grades for Selected') }}<span v-if="selectedRosters.length">&nbsp;({{ selectedRosters.length }})</span>
      </Button>
      <span class="text-sm text-ink-gray-6">
        {{ __('This section has no end date, so students can be finalized as they finish. Sending is final for those students.') }}
      </span>
    </div>
    <!-- No Students Message -->
    <div v-if="students.length === 0" class="text-ink-gray-5 text-center mt-4">
      {{ __('There are no students enrolled in this course.') }}
    </div>

    <!-- Gradebook Table -->
    <div v-else class="overflow-x-auto mx-2 sm:mx-5">
      <table class="min-w-full border-collapse border border-outline-gray-2">
        <thead>
          <!-- Assessment Titles Row -->
          <tr>
            <th scope="col" class="sticky left-0 z-10 border border-outline-gray-2 bg-surface-gray-2 px-2 py-2 sm:px-4 min-w-[180px]">
              {{ __('Student') }}
            </th>
            <th v-if="canSendSelected" scope="col"
              class="border border-outline-gray-2 bg-surface-gray-2 px-2 py-2 text-sm">
              {{ __('Send') }}
            </th>
            <th v-for="assessment in sortedAssessments" :key="assessment.assessment_criteria" scope="col"
              :class="assessment.extracredit_scac ? 'bg-surface-blue-1' : 'bg-surface-gray-2'"
              class="border border-outline-gray-2 px-2 py-2 sm:px-4 min-w-[120px] text-sm">
              <div class="flex flex-col items-center gap-0.5">
                <router-link v-if="assessment.type === 'Exam' && assessment.exam"
                  :to="{ name: 'ExamSubmissionCS', params: { courseName: props.courseName, examID: assessment.exam } }"
                  class="text-ink-blue-link hover:text-ink-blue-3 underline text-center">
                  {{ assessment.title }}
                </router-link>
                <router-link v-else-if="assessment.type === 'Assignment' && assessment.assignment"
                  :to="{ name: 'AssignmentSubmissionCS', params: { courseName: props.courseName, assignmentID: assessment.assignment } }"
                  class="text-ink-blue-link hover:text-ink-blue-3 underline text-center">
                  {{ assessment.title }}
                </router-link>
                <router-link v-else-if="assessment.type === 'Quiz' && assessment.quiz"
                  :to="{ name: 'QuizSubmissionCS', params: { courseName: props.courseName, quizID: assessment.quiz } }"
                  class="text-ink-blue-link hover:text-ink-blue-3 underline text-center">
                  {{ assessment.title }}
                </router-link>
                <router-link v-else-if="assessment.type === 'Discussion' && assessment.discussion"
                  :to="{ name: 'DiscussionActivitySubmissionCS', params: { courseName: props.courseName, discussionID: assessment.discussion } }"
                  class="text-ink-blue-link hover:text-ink-blue-3 underline text-center">
                  {{ assessment.title }}
                </router-link>
                <router-link v-else-if="assessment.type === 'Oral' && assessment.oral"
                  :to="{ name: 'OralActivitySubmissionCS', params: { courseName: props.courseName, activityID: assessment.oral } }"
                  class="text-ink-blue-link hover:text-ink-blue-3 underline text-center">
                  {{ assessment.title }}
                </router-link>
                <router-link v-else-if="assessment.type === 'Feedback' && assessment.feedback"
                  :to="{ name: 'FeedbackActivitySubmissionCS', params: { courseName: props.courseName, activityID: assessment.feedback } }"
                  class="text-ink-blue-link hover:text-ink-blue-3 underline text-center">
                  {{ assessment.title }}
                </router-link>
                <span v-else class="text-center">
                  {{ assessment.title }}
                </span>

                <span v-if="assessment.due_date" class="text-xs text-ink-gray-4">
                  {{ formatDueDate(assessment.due_date) }}
                </span>
              </div>
            </th>
            <!-- One subtotal per category (decisions/096). -->
            <th v-for="cat in categories" :key="'cat-' + cat.category_code" scope="col"
              class="border border-outline-gray-2 bg-surface-gray-3 px-2 py-2 sm:px-4 min-w-[100px] text-sm">
              {{ cat.title }}
            </th>
            <!-- The course grade (decisions/096a). -->
            <th scope="col" class="border border-outline-gray-2 bg-surface-gray-3 px-2 py-2 sm:px-4 min-w-[110px] text-sm">
              {{ __('Grade') }}
            </th>
          </tr>

          <!-- Weight Row -->
          <tr>
            <th scope="row"
              class="sticky left-0 z-10 border border-outline-gray-2 bg-surface-gray-1 px-2 py-1 sm:px-4 text-left text-xs text-ink-gray-5 font-medium">
              {{ __('Weight') }}
            </th>
            <!-- Keeps the weights under their own columns when the Send column shows. -->
            <td v-if="canSendSelected" class="border border-outline-gray-2 bg-surface-gray-1"></td>
            <td v-for="assessment in sortedAssessments" :key="'weight-' + assessment.assessment_criteria"
              :class="assessment.extracredit_scac ? 'bg-surface-blue-1' : 'bg-surface-gray-1'"
              class="border border-outline-gray-2 px-2 py-1 text-center text-xs text-ink-gray-5 font-medium">
              <span v-if="assessment.extracredit_scac" class="italic">
                {{ __('Max Extra: ') }} {{ assessment.fudgepoints_scac }}
              </span>
              <span v-else-if="categories.length" :title="__('Share of the final grade')">
                {{ categoryTitle(assessment.category_code) }} · {{ shareOf(assessment) }}%
              </span>
              <span v-else>
                {{ assessment.weight_scac }}%
              </span>
            </td>
            <td v-for="cat in categories" :key="'catw-' + cat.category_code"
              class="border border-outline-gray-2 bg-surface-gray-1 px-2 py-1 text-center text-xs text-ink-gray-5 font-medium">
              {{ cat.weight }}%<span v-if="cat.drop_lowest"> · {{ __('drop {0}').format(cat.drop_lowest) }}</span>
            </td>
            <td class="border border-outline-gray-2 bg-surface-gray-1 px-2 py-1 text-center text-xs text-ink-gray-5 font-medium">
              {{ __('Missing work counts as 0') }}
            </td>
          </tr>
        </thead>

        <tbody>
          <tr v-for="student in students" :key="student.student_card" class="hover:bg-surface-gray-1 transition-colors">
            <!-- Student Name: the row's header, so each grade cell is read with its student. -->
            <th scope="row" class="sticky left-0 z-10 border border-outline-gray-2 bg-surface-white px-2 py-2 sm:px-4 text-left font-normal">
              <div class="flex items-center justify-between gap-1">
                <Tooltip
                  :text="`${__('Program')}: ${student.program_std_scr}\n${__('Audit')}: ${student.audit_bool ? __('Yes') : __('No')}\n${__('Active')}: ${student.active ? __('Yes') : __('No')}`"
                  placement="bottom" arrow-class="fill-surface-white">
                  <span class="truncate text-sm font-medium max-w-[140px]">
                    {{ student.stuname_roster }}
                  </span>
                </Tooltip>

                <!-- Incompletes (decisions/119 §1). -->
                <div v-if="(canMarkIncomplete(student) && (student.incomplete || rowHasNullGrades(student))) || isOpenIncomplete(student)" class="flex shrink-0 items-center gap-1">
                  <Badge v-if="isOpenIncomplete(student)" theme="orange" size="sm"
                    :label="__('Incomplete until {0}').format(formatDay(student.incomplete_until))"
                    :title="student.incomplete_reason" />
                  <Button v-if="canMarkIncomplete(student) && !student.incomplete && rowHasNullGrades(student)" size="sm" variant="ghost"
                    @click="openIncomplete(student)">{{ __('Incomplete') }}</Button>
                  <Button v-if="canMarkIncomplete(student) && student.incomplete" size="sm" variant="ghost"
                    @click="clearIncomplete(student)">{{ __('Clear') }}</Button>
                  <Button v-if="isFinalized && isOpenIncomplete(student) && canGrade" size="sm" variant="solid"
                    theme="blue" :disabled="hasUnsavedChanges || rowHasNullGrades(student)"
                    :title="rowHasNullGrades(student) ? __('Fill in every assessment first.') : ''"
                    @click="sendIncomplete(student)">{{ __('Send Grade') }}</Button>
                </div>
                <Tooltip :text="`${__('Send Email to')} ${student.stuname_roster}`" placement="bottom"
                  arrow-class="fill-surface-white">
                  <a :aria-label="__('Send Email to {0}').format(student.stuname_roster)" :href="`mailto:${student.stuemail_rc}`"
                    class="shrink-0 rounded p-1 text-ink-gray-4 transition-colors hover:bg-surface-blue-1 hover:text-ink-blue-2">
                    <Send class="h-3.5 w-3.5 sm:h-4 sm:w-4" />
                  </a>
                </Tooltip>
              </div>
            </th>
            <td v-if="canSendSelected"
              class="border border-outline-gray-2 px-2 py-2 text-center">
              <input v-if="student.active && !student.audit_bool" type="checkbox"
                :value="student.name" v-model="selectedRosters"
                :aria-label="__('Select {0}').format(student.stuname_roster)" />
              <span v-else class="text-xs text-ink-gray-5">{{ __('Sent') }}</span>
            </td>

            <!-- Grade Cells -->
            <td v-for="assessment in sortedAssessments" :key="assessment.assessment_criteria"
              :class="[assessment.extracredit_scac ? 'bg-surface-blue-1' : '', weightStatus(student, assessment) ? 'bg-surface-gray-2' : '']"
              :title="weightNote(student, assessment)"
              class="border border-outline-gray-2 px-1 py-1.5 sm:px-2">
              <div v-if="weightStatus(student, assessment) === 'Excused'" class="flex items-center justify-center gap-1">
                <span class="rounded bg-surface-gray-3 px-1.5 text-xs font-semibold text-ink-gray-7">{{ __('EX') }}</span>
                <button
                  class="shrink-0 rounded p-0.5 text-ink-gray-4 hover:text-ink-gray-7 hover:bg-surface-gray-2 transition-colors"
                  :aria-label="__('Dates, late deduction and excuse')" :title="__('Dates, late deduction and excuse')"
                  @click="openDates(student, assessment)">
                  <Clock class="h-3.5 w-3.5" />
                </button>
              </div>
              <div v-else class="flex items-center gap-1">
                <input type="number"
                  :aria-label="__('{0}: {1}').format(student.stuname_roster, assessment.title)"
                  :disabled="rowLocked(student)"
                  class="w-full min-w-[50px] text-center text-sm border border-outline-gray-1 bg-surface-white text-ink-gray-9 rounded px-1 py-1 focus:border-outline-blue-1 focus:ring-1 focus:ring-outline-blue-1 outline-none transition-colors disabled:bg-surface-gray-1 disabled:text-ink-gray-6 disabled:cursor-not-allowed"
                  :class="[isCellChanged(student, assessment) ? 'border-outline-blue-1 !bg-surface-blue-1 text-ink-blue-2' : '', weightStatus(student, assessment) ? 'text-ink-gray-5 line-through' : '']"
                  :value="assessment.extracredit_scac ? getExtraCredit(student, assessment) : getRegularGrade(student, assessment)"
                  @input="assessment.extracredit_scac
                    ? markExtraCreditAsChanged(student, assessment, $event.target.value)
                    : markRegularGradeAsChanged(student, assessment, $event.target.value)" />
                <button :aria-label="__('Save')" v-if="isCellChanged(student, assessment) && !rowLocked(student)"
                  class="shrink-0 rounded p-0.5 text-ink-blue-2 hover:text-ink-blue-3 hover:bg-surface-blue-2 transition-colors"
                  @click="saveCell(student, assessment)">
                  <Save class="h-3.5 w-3.5" />
                </button>
                <!-- This student's dates and the late deduction (decisions/082). -->
                <button
                  class="shrink-0 rounded p-0.5 text-ink-gray-4 hover:text-ink-gray-7 hover:bg-surface-gray-2 transition-colors"
                  :aria-label="__('Dates, late deduction and excuse')" :title="__('Dates, late deduction and excuse')"
                  @click="openDates(student, assessment)">
                  <Clock class="h-3.5 w-3.5" />
                </button>
              </div>
              <div v-if="lateDeduction(student, assessment)" class="mt-0.5 text-center text-xs"
                :class="cellOf(student, assessment).late_adjusted_card ? 'text-ink-gray-5' : 'text-ink-amber-3'">
                {{ __('{0} late of {1}').format('−' + lateDeduction(student, assessment), cellOf(student, assessment).late_base_card) }}
              </div>
            </td>
            <td v-for="cat in categories" :key="'cats-' + cat.category_code"
              class="border border-outline-gray-2 bg-surface-gray-1 px-2 py-1.5 text-center text-sm font-medium text-ink-gray-8">
              {{ student.category_scores?.[cat.category_code] ?? '—' }}
            </td>
            <td class="border border-outline-gray-2 bg-surface-gray-1 px-2 py-1.5 text-center text-sm"
              :title="student.course_grade?.final ? __('Sent: the grade on the transcript') : __('Current grade, updated when grades are saved')">
              <template v-if="student.course_grade">
                <span class="font-semibold"
                  :class="student.course_grade.grade_pass === 'Fail' ? 'text-ink-red-3' : 'text-ink-gray-9'">
                  {{ student.course_grade.score }}<span v-if="student.course_grade.grade"> · {{ student.course_grade.grade }}</span>
                </span>
                <div v-if="student.course_grade.final" class="text-xs text-ink-gray-5">{{ __('Sent') }}</div>
              </template>
              <span v-else class="text-ink-gray-5">—</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    </template>
    <AbsenceDecisionModal ref="absenceDecisions" />
    <StudentDatesModal ref="studentDates" @changed="gradebook.reload()" />
    <Dialog v-model="incompleteDialog.show" :options="{ title: __('Mark Incomplete') }">
      <template #body-content>
        <div class="space-y-3">
          <p class="text-sm text-ink-gray-7">
            {{ __('{0} does not count as ungraded, so you can send the class\'s grades. Their row stays open until you send their grade or the date passes.').format(incompleteDialog.student?.stuname_roster) }}
          </p>
          <FormControl type="date" :label="__('Complete by')" v-model="incompleteDialog.until" />
          <FormControl type="textarea" :label="__('Reason')" v-model="incompleteDialog.reason" />
        </div>
      </template>
      <template #actions>
        <Button variant="solid" class="w-full" :loading="incompleteDialog.saving"
          :disabled="!incompleteDialog.reason || !incompleteDialog.until" @click="saveIncomplete">
          {{ __('Mark Incomplete') }}
        </Button>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { userLocale } from '@seminary/portal-shell'
import PageHeader from '@/components/PageHeader.vue'
import AbsenceDecisionModal from '@/components/Modals/AbsenceDecisionModal.vue'
import StudentDatesModal from '@/components/Modals/StudentDatesModal.vue'
import { Badge, Breadcrumbs, Button, createResource, Dialog, FormControl, Tooltip, call, toast } from 'frappe-ui'
import { ref, computed, watch, onMounted, onBeforeUnmount, inject } from 'vue'
import { Send, Save, Clock } from 'lucide-vue-next'
import { useRoute } from 'vue-router';
const route = useRoute();
const user = inject('$user');
const props = defineProps({
  courseName: {
    type: String,
    required: true,
  },
})

const students = ref([]); // Array of students
const assessments = ref([]); // Array of assessment criteria
const changedCells = ref({}); // Track changed cells
const sendingGrades = ref(false);
const selectedRosters = ref([]);
const sendingSelected = ref(false);

// UX only: the server refuses get_gradebook for anyone who is not course
// staff (p007 §2.4); this just spares a student the empty page.
onMounted(() => {
  if (user.data?.name && !user.data?.is_moderator && !user.data?.is_instructor) {
    window.location.href = '/courses'
  }
})

const course = createResource({
  url: 'seminary.seminary.utils.get_course_details',
  params: {
    course: props.courseName,
  },
  auto: true,
})

const courseSchedule = createResource({
  url: 'frappe.client.get_value',
  params: {
    doctype: 'Course Schedule',
    fieldname: ['workflow_state', 'open_ended'],
    filters: { name: props.courseName },
  },
  auto: true,
})

// Optional feature: an ordinary section answers is_cbe false, and a failure
// here must not take the gradebook down with it.
const competencyContext = createResource({
  url: 'seminary.seminary.cbe_api.get_competency_context',
  makeParams: () => ({ course_schedule: props.courseName }),
  auto: true,
  onError: () => { },
})

const isCbe = computed(() => !!competencyContext.data?.is_cbe)

// Students over the absence limit need a decision before grades go (ADR 081).
const absenceDecisions = ref(null)

const canSendGrades = computed(() => {
  if (!user?.data) return false;
  const hasRole =
    user.data.is_evaluator ||
    user.data.is_instructor ||
    user.data.is_moderator;
  return hasRole && courseSchedule.data?.workflow_state === 'Grading';
})

// Partial finalization exists only for open-ended sections, which serve a
// self-paced competency framework (ADR 065 section 7a). A dated section keeps
// its all-or-nothing guarantee, so the control does not appear at all.
const canSendSelected = computed(
  () => canSendGrades.value && !!courseSchedule.data?.open_ended
)

const sendSelected = async () => {
  const names = students.value
    .filter((s) => selectedRosters.value.includes(s.name))
    .map((s) => s.stuname_roster)
  const message = __(
    'Send grades for {0}? This writes their transcript and cannot be undone. The section stays open for everyone else.'
  ).format(names.join(', '));
  if (!window.confirm(message)) return;

  sendingSelected.value = true;
  try {
    if (!(await absenceDecisions.value.ask(props.courseName, selectedRosters.value))) return;
    const res = await call('seminary.seminary.api.send_selected_grades', {
      course_schedule: props.courseName,
      rosters: JSON.stringify(selectedRosters.value),
    });
    toast.success(__('Grades sent for {0} student(s)').format(res.finalized));
    selectedRosters.value = [];
    courseSchedule.reload();
    gradebook.reload();
  } catch (e) {
    toast.error(e.messages?.[0] || e.message || __('Failed to send grades'));
  } finally {
    sendingSelected.value = false;
  }
}

const isFinalized = computed(() => {
  const state = courseSchedule.data?.workflow_state;
  return state === 'Closed' || state === 'Cancelled';
})

const finalizedMessage = computed(() => {
  if (courseSchedule.data?.workflow_state === 'Cancelled') {
    return __('This course has been cancelled. The gradebook is read-only.');
  }
  if (hasOpenIncompletes.value) {
    return __('Grades for this course have been sent. Only students with an open Incomplete can still be graded. To change a sent grade, raise a Grade Change Request.');
  }
  return __('Grades for this course have already been sent. The gradebook is read-only. To change a grade, raise a Grade Change Request.');
})

// Incompletes (decisions/119 §1): marked before Send Grades; the student's row
// stays open after the course closes until their own grade is sent.
const isOpenIncomplete = (student) =>
  !!student.incomplete && !!student.active && !student.incomplete_resolution
const hasOpenIncompletes = computed(() => students.value.some(isOpenIncomplete))
const canGrade = computed(() => !!(user?.data?.is_evaluator || user?.data?.is_instructor || user?.data?.is_moderator))
// Only where the scale has an Incomplete code, and only for a student with work
// still to do: anything else would be an error the instructor can't fix.
const canMarkIncomplete = (student) =>
  canSendGrades.value && !!course.data?.incompletes_enabled && !courseSchedule.data?.open_ended &&
  student.active && !student.audit_bool
const rowLocked = (student) => isFinalized.value && !isOpenIncomplete(student)
const rowHasNullGrades = (student) =>
  assessments.value.some((def) => {
    const cell = student.assessments.find((a) => a.assessment_criteria === def.assessment_criteria)
    return !cell?.excused && (!cell || !cell.graded_card)
  })
const formatDay = (value) => (value ? new Date(value + 'T00:00:00').toLocaleDateString(userLocale()) : '')

const incompleteDialog = ref({ show: false, student: null, until: '', reason: '', saving: false })
const openIncomplete = (student) => {
  incompleteDialog.value = { show: true, student, until: '', reason: '', saving: false }
}
const saveIncomplete = async () => {
  const d = incompleteDialog.value
  d.saving = true
  try {
    await call('seminary.seminary.incompletes.mark_incomplete', {
      roster: d.student.name,
      reason: d.reason,
      until: d.until,
    })
    d.show = false
    toast.success(__('{0} is marked Incomplete').format(d.student.stuname_roster))
    gradebook.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || e.message || __('Could not mark Incomplete'))
  } finally {
    d.saving = false
  }
}
const clearIncomplete = async (student) => {
  try {
    await call('seminary.seminary.incompletes.clear_incomplete', { roster: student.name })
    gradebook.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || e.message || __('Could not clear the Incomplete'))
  }
}
const sendIncomplete = async (student) => {
  if (!confirm(__('Send the final grade for {0}? This writes their transcript and cannot be undone.').format(student.stuname_roster))) return
  try {
    await call('seminary.seminary.incompletes.send_incomplete_grade', { roster: student.name })
    toast.success(__('Grade sent for {0}').format(student.stuname_roster))
    gradebook.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || e.message || __('Failed to send the grade'))
  }
}

const hasNullGrades = computed(() => {
  for (const student of students.value) {
    if (!student.active || student.audit_bool || student.incomplete) continue;
    for (const def of assessments.value) {
      const cell = student.assessments.find(
        (a) => a.assessment_criteria === def.assessment_criteria
      );
      if (cell?.excused) continue;
      if (!cell || !cell.graded_card) return true;
    }
  }
  return false;
})

const sendGrades = async () => {
  if (!confirm(__('Send all grades and close the course? This finalizes grades on the transcript and cannot be undone.'))) return;
  sendingGrades.value = true;
  try {
    if (!(await absenceDecisions.value.ask(props.courseName))) return;
    await call('seminary.seminary.api.send_grades', {
      doc: JSON.stringify({ name: props.courseName }),
    });
    toast.success(__('Grades sent successfully'));
    courseSchedule.reload();
    gradebook.reload();
  } catch (e) {
    toast.error(e.messages?.[0] || e.message || __('Failed to send grades'));
  } finally {
    sendingGrades.value = false;
  }
}

const gradebook = createResource({
  url: 'seminary.seminary.utils.get_gradebook',
  params: {
    course: props.courseName,
  },
  auto: true,
  onSuccess(data) {
    if (!data || data.length === 0) {
      students.value = []
      assessments.value = []
      return
    }
    students.value = data.map((student) => ({
      ...student,
      assessments: student.assessments.map((assessment) => ({
        ...assessment,
        rawscore_card: assessment.rawscore_card ?? null,
        actualextrapt_card: assessment.actualextrapt_card ?? null,
        graded_card: assessment.graded_card ? 1 : 0,
      })),
    }))
    assessments.value = data[0]?.assessments || []
  },
  onError(err) {
    console.error('Error loading gradebook:', err)
  },
})

//Sort Assessments by due_date and alphabetically
const sortedAssessments = computed(() => {
  return [...assessments.value].sort((a, b) => {
    // Sort by due_date (earlier dates first, null dates last)
    if (!a.due_date && b.due_date) return 1; // `a` has no due_date, move it to the right
    if (a.due_date && !b.due_date) return -1; // `b` has no due_date, move it to the right
    if (a.due_date && b.due_date) {
      const dateA = new Date(a.due_date);
      const dateB = new Date(b.due_date);
      if (dateA < dateB) return -1; // Earlier date first
      if (dateA > dateB) return 1; // Later date last
    }

    // If due_date is the same or null, sort alphabetically by title
    return a.title.localeCompare(b.title);
  });
});

// Categories, dropped scores and excuses (decisions/096). The server works out
// each student's weights; the page only shows them.
const categoryData = createResource({
  url: 'seminary.seminary.gradebook_weights.get_categories',
  makeParams: () => ({ course: props.courseName }),
  auto: true,
  onError: () => { },
})
const categories = computed(() => categoryData.data?.categories || [])
const categoryTitle = (code) => categories.value.find((c) => c.category_code === code)?.title || __('No category')
const shareOf = (assessment) =>
  Math.round((categoryData.data?.shares?.[assessment.assessment_criteria] || 0) * 100) / 100
const weightStatus = (student, assessment) => cellOf(student, assessment).weight_status || null
const weightNote = (student, assessment) => {
  const cell = cellOf(student, assessment)
  if (cell.weight_status === 'Excused') {
    return __('Excused: does not count. {0}').format(cell.excused_reason || '')
  }
  if (cell.weight_status === 'Dropped') {
    const cat = categories.value.find((c) => c.category_code === assessment.category_code)
    const n = assessments.value.filter((a) => a.category_code === assessment.category_code).length
    return __('One of the lowest {0} of {1} in {2}, dropped: does not count.').format(cat?.drop_lowest || 1, n, cat?.title || '')
  }
  return ''
}

// Dates and late deductions (decisions/082 section 7).
const studentDates = ref(null)
const cellOf = (student, assessment) =>
  student.assessments.find((a) => a.assessment_criteria === assessment.assessment_criteria) || {}
const lateDeduction = (student, assessment) => {
  const cell = cellOf(student, assessment)
  return cell.graded_card && cell.late_deduction_card ? cell.late_deduction_card : 0
}
const openDates = (student, assessment) =>
  studentDates.value.show(props.courseName, student, assessment, cellOf(student, assessment))

// Get cell data for a specific student and assessment
const getCellData = (student, assessment) => {
  const cell = student.assessments.find(
    (a) => a.assessment_criteria === assessment.assessment_criteria
  );
  return assessment.extracredit_scac ? cell.actualextrapt_card : cell.rawscore_card;
};

// Empty input renders as blank when the cell isn't graded; an actual graded
// zero renders as "0". The graded_card flag is the source of truth (the Float
// column on CARD is NOT NULL DEFAULT 0 — see ADR 013).
const cellInputValue = (cell, field) => {
  if (!cell || !cell.graded_card) return '';
  const raw = cell[field];
  return raw === null || raw === undefined ? '' : raw;
};

const parseGradeInput = (value) => {
  if (value === '' || value === null || value === undefined) return null;
  const num = parseFloat(value);
  return isNaN(num) ? null : num;
};

// Get extra credit for a specific student and assessment
const getExtraCredit = (student, assessment) => {
  const cell = student.assessments.find(
    (a) => a.assessment_criteria === assessment.assessment_criteria
  );
  return cellInputValue(cell, 'actualextrapt_card');
};

// Get regular grade for a specific student and assessment
const getRegularGrade = (student, assessment) => {
  const cell = student.assessments.find(
    (a) => a.assessment_criteria === assessment.assessment_criteria
  );
  return cellInputValue(cell, 'rawscore_card');
};

const applyCellChange = (cell, field, value) => {
  const parsed = parseGradeInput(value);
  cell[field] = parsed;
  cell.graded_card = parsed === null ? 0 : 1;
  changedCells.value[cell.name] = true;
};

// Mark a cell as changed
const markCellAsChanged = (student, assessment, value) => {
  const cell = student.assessments.find(
    (a) => a.assessment_criteria === assessment.assessment_criteria
  );
  if (cell) {
    const field = assessment.extracredit_scac ? 'actualextrapt_card' : 'rawscore_card';
    applyCellChange(cell, field, value);
  }
};

// Mark extra credit as changed
const markExtraCreditAsChanged = (student, assessment, value) => {
  const cell = student.assessments.find(
    (a) => a.assessment_criteria === assessment.assessment_criteria
  );
  if (cell) {
    applyCellChange(cell, 'actualextrapt_card', value);
  }
};

// Mark regular grade as changed
const markRegularGradeAsChanged = (student, assessment, value) => {
  const cell = student.assessments.find(
    (a) => a.assessment_criteria === assessment.assessment_criteria
  );
  if (cell) {
    applyCellChange(cell, 'rawscore_card', value);
  }
};

// Check if a cell is changed
const isCellChanged = (student, assessment) => {
  const cell = student.assessments.find(
    (a) => a.assessment_criteria === assessment.assessment_criteria
  );
  return cell && changedCells.value[cell.name];
};

// Save a single cell (existing - for individual save button)
const saveCell = async (student, assessment) => {
  const cell = student.assessments.find(
    (a) => a.assessment_criteria === assessment.assessment_criteria
  )
  if (!cell) return

  try {
    const fieldToUpdate = assessment.extracredit_scac ? 'actualextrapt_card' : 'rawscore_card'
    const valueToUpdate = assessment.extracredit_scac ? cell.actualextrapt_card : cell.rawscore_card
    // CARD's grade column is NOT NULL DEFAULT 0; coerce null to 0 at the
    // boundary and let graded_card carry the real "ungraded" signal.
    const dbValue = valueToUpdate === null || valueToUpdate === undefined ? 0 : valueToUpdate

    await call('frappe.client.set_value', {
      doctype: 'Course Assess Results Detail',
      name: cell.name,
      fieldname: {
        [fieldToUpdate]: dbValue,
        graded_card: cell.graded_card,
      },
    })

    delete changedCells.value[cell.name]
    toast.success(__('Grade saved successfully'))
    // A new score moves the course grade and can change which score is
    // dropped; reload unless that would lose other unsaved cells.
    if (!hasUnsavedChanges.value) gradebook.reload()
  } catch (error) {
    console.error('Error saving cell:', error)
    toast.error(error.messages?.[0] || error)
  }
}

// Save ALL changed cells at once
const saveAllChanges = async () => {
  const changedKeys = Object.keys(changedCells.value)
  if (changedKeys.length === 0) {
    toast.info(__('No changes to save'))
    return
  }

  let savedCount = 0
  let errors = []

  for (const student of students.value) {
    for (const cell of student.assessments) {
      if (!changedCells.value[cell.name]) continue

      try {
        // Determine which field to save
        const isExtraCredit = assessments.value.find(
          (a) => a.assessment_criteria === cell.assessment_criteria
        )?.extracredit_scac

        const fieldToUpdate = isExtraCredit ? 'actualextrapt_card' : 'rawscore_card'
        const valueToUpdate = isExtraCredit ? cell.actualextrapt_card : cell.rawscore_card
        const dbValue = valueToUpdate === null || valueToUpdate === undefined ? 0 : valueToUpdate

        await call('frappe.client.set_value', {
          doctype: 'Course Assess Results Detail',
          name: cell.name,
          fieldname: {
            [fieldToUpdate]: dbValue,
            graded_card: cell.graded_card,
          },
        })

        delete changedCells.value[cell.name]
        savedCount++
      } catch (error) {
        console.error('Error saving cell:', cell.name, error)
        errors.push(cell.name)
      }
    }
  }

  if (errors.length > 0) {
    toast.error(__('Failed to save {0} grade(s)').format(errors.length))
  } else {
    toast.success(__('Saved {0} grade(s) successfully').format(savedCount))
    gradebook.reload()
  }
}

// Check if there are unsaved changes
const hasUnsavedChanges = computed(() => {
  return Object.keys(changedCells.value).length > 0
})

// Keyboard shortcut: Ctrl+S to save all
const keyboardShortcut = (e) => {
  if (e.key === 's' && (e.ctrlKey || e.metaKey)) {
    e.preventDefault()
    saveAllChanges()
  }
}

onMounted(() => {
  window.addEventListener('keydown', keyboardShortcut)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', keyboardShortcut)
})

// Only reload if route changes (e.g., different course)
watch(
  () => route.params.courseName,
  (newVal) => {
    if (newVal) {
      students.value = []
      assessments.value = []
      changedCells.value = {}
      gradebook.reload()
    }
  }
)


const formatDueDate = (dateString) => {
  if (!dateString) return ''; // Handle empty or undefined dates

  const date = new Date(dateString); // Parse the date string
  if (isNaN(date)) return ''; // Handle invalid dates

  // Format the date to show only day and month
  return new Intl.DateTimeFormat(userLocale(), { day: '2-digit', month: 'short' }).format(date);
};

const breadcrumbs = computed(() => {
  let items = [{ label: __('Courses'), route: { name: 'Courses' } }]
  items.push({
    label: course?.data?.course,
    route: { name: 'CourseDetail', params: { courseName: props.courseName } },
  })
  items.push({
    label: __('Gradebook'),
    route: { name: 'Gradebook', params: { courseName: props.courseName } },
  })
  return items
})
</script>