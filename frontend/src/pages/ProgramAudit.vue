<template>
  <div v-if="isStudent || viewing">
    <!-- An advisor opens an advisee's audit read-only (decisions/127 §5). -->
    <PageHeader :title="readOnly && audit.data ? __('Degree Audit: {0}', [audit.data.student_name]) : __('Program Audit')" />

    <div class="px-5 py-4">
      <!-- PE Selector -->
      <div v-if="enrollments.data && enrollments.data.length > 1" class="mb-4">
        <label for="program-audit-enrollment" class="text-sm font-medium text-ink-gray-6 mb-1 block">{{ __('Program Enrollment') }}</label>
        <select id="program-audit-enrollment" v-model="selectedPE" @change="loadAudit"
          class="border border-outline-gray-2 bg-surface-white text-ink-gray-9 rounded-md px-3 py-2 text-sm w-full max-w-md">
          <option v-for="pe in enrollments.data" :key="pe.name" :value="pe.name">
            {{ pe.program }} {{ pe.pgmenrol_active ? '' : '(Inactive)' }}
          </option>
        </select>
      </div>

      <!-- Loading -->
      <div v-if="audit.loading" class="flex justify-center py-12">
        <LoadingIndicator class="w-8 h-8" />
      </div>

      <!-- Audit Data -->
      <div v-else-if="audit.data">
        <!-- What the audit reads (decisions/117 §1) -->
        <div class="mb-1 text-base font-semibold text-ink-gray-8">
          {{ audit.data.program }}
          <span v-if="audit.data.catalog_year" class="text-sm font-normal text-ink-gray-5">
            · {{ __('Catalog {0}', [audit.data.catalog_year]) }}
          </span>
        </div>
        <div v-if="!readOnly && audit.data.academic_advisor" class="mb-2 text-sm text-ink-gray-6">
          {{ __('Academic advisor:') }}
          <span class="font-medium text-ink-gray-8">{{ audit.data.academic_advisor.name }}</span>
          <template v-if="audit.data.academic_advisor.person">
            ·
            <router-link :to="{ name: 'Inbox', query: { compose: 1, recipient: audit.data.academic_advisor.person } }"
              class="text-ink-blue-3 hover:underline">{{ __('Send a message') }}</router-link>
          </template>
        </div>
        <div v-if="audit.data.disclaimer" class="mb-3 text-xs text-ink-gray-4 italic">
          {{ audit.data.disclaimer }}
        </div>

        <!-- Graduation Eligibility Banner, with what still stands in the way (decisions/117 §2) -->
        <div class="mb-4 px-4 py-3 rounded-lg text-sm"
          :class="eligibilityBannerClass">
          <div class="font-semibold">{{ eligibilityBannerLabel }}</div>
          <ul v-if="audit.data.blocking && audit.data.blocking.length" class="mt-2 ml-4 list-disc font-normal">
            <li v-for="(line, i) in audit.data.blocking" :key="'block-' + i">{{ line }}</li>
          </ul>
        </div>

        <!-- Graduation Request CTA -->
        <div v-if="showGradRequestSection" class="mb-4 border rounded-lg p-4 bg-surface-white">
          <!-- No request yet, candidate -->
          <div v-if="!audit.data.graduation_request && audit.data.grad_candidate" class="flex items-center justify-between gap-4">
            <div>
              <div class="font-semibold text-ink-gray-8">{{ __('Ready to graduate?') }}</div>
              <div class="text-sm text-ink-gray-5 mt-1">
                <template v-if="audit.data.graduation_eligible">
                  {{ __("You meet the program's graduation request criteria. File a request to begin the approval process.") }}
                </template>
                <template v-else>
                  {{ __('You may file a request to begin the graduation process. You must pass the courses you are currently in for it to be accepted.') }}
                </template>
              </div>
            </div>
            <Button variant="solid" :loading="gradRequestSubmitting" @click="openGradRequestDialog">
              {{ __('Request Graduation') }}
            </Button>
          </div>

          <!-- Awaiting Payment (only when a fee actually applies) -->
          <div v-else-if="audit.data.graduation_request && audit.data.graduation_request.workflow_state === 'Awaiting Payment' && !gradReqIsFree">
            <div class="flex items-center justify-between gap-4">
              <div>
                <div class="font-semibold text-ink-gray-8">{{ __('Graduation Request — Awaiting Payment') }}</div>
                <div class="text-sm text-ink-gray-5 mt-1">
                  {{ __('Your request was filed on') }} {{ audit.data.graduation_request.request_date }}.
                  {{ __('Pay the invoice to advance to approval.') }}
                </div>
                <div v-if="audit.data.graduation_request.paid_percent != null" class="mt-2 text-xs text-ink-gray-5">
                  {{ __('Paid') }}: {{ Math.round(audit.data.graduation_request.paid_percent) }}%
                </div>
              </div>
              <a v-if="firstUnpaidInvoice"
                :href="`/app/sales-invoice/${encodeURIComponent(firstUnpaidInvoice.name)}`"
                class="text-ink-blue-3 hover:underline text-sm font-medium">
                {{ __('View Invoice') }}
              </a>
            </div>
          </div>

          <!-- Under Review: Academic / Financial Review, plus a free request's
               Awaiting Payment (which has no fee to settle) -->
          <div v-else-if="audit.data.graduation_request && ['Academic Review', 'Financial Review', 'Awaiting Payment'].includes(audit.data.graduation_request.workflow_state)"
            class="text-ink-blue-3 font-semibold">
            {{ __('Graduation Request — Under Review') }}
            <span v-if="!gradReqIsFree" class="text-sm text-ink-gray-5 font-normal ml-1">
              ({{ audit.data.graduation_request.workflow_state }})
            </span>
            <div class="text-sm text-ink-gray-5 font-normal mt-1">
              {{ __('Filed on') }} {{ audit.data.graduation_request.request_date }}.
              {{ __('Your request is being reviewed by school staff.') }}
            </div>
          </div>

          <!-- Approved -->
          <div v-else-if="audit.data.graduation_request && audit.data.graduation_request.workflow_state === 'Approved'"
            class="text-ink-green-3 font-semibold">
            {{ __('Graduation Request approved.') }}
            <span class="text-sm text-ink-gray-5 font-normal ml-1">
              {{ __('Filed on') }} {{ audit.data.graduation_request.request_date }}.
            </span>
          </div>

          <!-- Draft (rare — between insert and submit) -->
          <div v-else-if="audit.data.graduation_request && audit.data.graduation_request.workflow_state === 'Draft'"
            class="text-ink-gray-6">
            {{ __('Graduation Request is being prepared.') }}
          </div>
        </div>

        <!-- Progress Summary Cards -->
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-6">
          <!-- Credits Card -->
          <div v-if="audit.data.program_type === 'Credits-based' && audit.data.counts_credits !== false" class="border rounded-lg p-4 bg-surface-white">
            <div class="text-sm text-ink-gray-5 mb-1">{{ __('Program Credits') }}</div>
            <div class="text-lg font-bold text-ink-gray-8 mb-2">
              {{ formatCredits(audit.data.credits_earned) }} / {{ formatCredits(audit.data.effective_credits_required) }}
            </div>
            <ProgressBar :progress="creditPercent" size="md" />
            <div v-if="audit.data.transfer_credits_earned" class="mt-2 text-xs text-ink-gray-5">
              {{ __('{0} of them transfer credits', [formatCredits(audit.data.transfer_credits_earned)]) }}
            </div>
          </div>

          <!-- Terms Card (Time-based) -->
          <div v-if="audit.data.program_type === 'Time-based'" class="border rounded-lg p-4 bg-surface-white">
            <div class="text-sm text-ink-gray-5 mb-1">{{ __('Term Progress') }}</div>
            <div class="text-lg font-bold text-ink-gray-8 mb-2">
              {{ __('Term') }} {{ audit.data.current_term }} {{ __('of') }} {{ audit.data.terms_required }}
            </div>
            <ProgressBar :progress="termPercent" size="md" />
          </div>

          <!-- Emphasis Cards -->
          <div v-for="emph in audit.data.emphases" :key="emph.emphasis_track"
            class="border rounded-lg p-4 bg-surface-white">
            <div class="text-sm text-ink-gray-5 mb-1">{{ emph.track_name }}</div>
            <div class="text-lg font-bold text-ink-gray-8 mb-2">
              {{ formatCredits(emph.credits_capped) }} / {{ formatCredits(emph.credits_required) }}
              <span v-if="emph.max_credits > 0" class="text-xs text-ink-gray-4 font-normal">
                ({{ __('cap') }}: {{ formatCredits(emph.max_credits) }})
              </span>
            </div>
            <ProgressBar :progress="emphPercent(emph)" size="md" />
            <div v-if="emph.mandatory_remaining.length" class="mt-2 text-xs text-ink-amber-3">
              {{ __('Remaining') }}: {{ emph.mandatory_remaining.join(', ') }}
            </div>
          </div>

          <!-- Elective Credits Card -->
          <div v-if="audit.data.program_type === 'Credits-based' && audit.data.counts_credits !== false" class="border rounded-lg p-4 bg-surface-white">
            <div class="text-sm text-ink-gray-5 mb-1">{{ __('Elective Credits') }}</div>
            <div class="text-lg font-bold text-ink-gray-8 mb-2">
              {{ formatCredits(audit.data.elective_credits_earned) }} / {{ audit.data.elective_credits_needed ? formatCredits(audit.data.elective_credits_needed) : '—' }}
            </div>
          </div>

          <!-- Limits Card (decisions/117 §3) -->
          <div v-if="audit.data.limits && audit.data.limits.length" class="border rounded-lg p-4 bg-surface-white">
            <div class="text-sm text-ink-gray-5 mb-2">{{ __('Limits') }}</div>
            <div v-for="limit in audit.data.limits" :key="limit.key" class="flex items-start justify-between gap-3 py-1 text-sm">
              <span class="text-ink-gray-7">{{ limit.label }}</span>
              <span class="text-right">
                <span class="font-semibold" :class="limitClass(limit)">{{ limitValue(limit) }}</span>
                <div v-if="limit.detail" class="text-xs text-ink-gray-5">{{ limit.detail }}</div>
              </span>
            </div>
          </div>
        </div>

        <!-- Mandatory Courses Table: Program Requirements -->
        <div class="mb-6">
          <h3 class="text-md font-semibold text-ink-gray-7 mb-3">{{ __('Program Requirements') }}</h3>
          <div v-if="programMandatoryCourses.length">
            <table class="w-full text-sm">
              <thead>
                <tr class="border-b text-left text-ink-gray-6">
                  <th class="py-2 px-3 font-medium">{{ __('Course') }}</th>
                  <th class="py-2 px-3 font-medium">{{ __('Credits') }}</th>
                  <th class="py-2 px-3 font-medium">{{ __('Status') }}</th>
                  <th class="py-2 px-3 font-medium">{{ __('Grade') }}</th>
                  <th class="py-2 px-3 font-medium">{{ __('Action') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="mc in programMandatoryCourses" :key="mc.course" class="border-b">
                  <td class="py-2 px-3">{{ mc.course_name }}</td>
                  <td class="py-2 px-3">{{ formatCredits(mc.credits) }}</td>
                  <td class="py-2 px-3">
                    <Badge :theme="statusTheme(mc.status)" :label="mc.status" />
                    <div v-if="exceptionNote(mc)" class="text-xs text-ink-gray-5 mt-1">
                      {{ exceptionNote(mc) }}
                    </div>
                    <div v-if="mc.transfer" class="mt-1">
                      <Badge theme="blue" :label="__('Transfer')" />
                      <div class="text-xs text-ink-gray-5 mt-1">{{ transferNote(mc.transfer) }}</div>
                    </div>
                  </td>
                  <td class="py-2 px-3">{{ mc.grade_code }}</td>
                  <td class="py-2 px-3">
                    <button v-if="canRequestException(mc)"
                      class="text-ink-blue-3 hover:underline text-xs"
                      @click="openExceptionDialog(mc)">
                      {{ __('Request substitution or waiver') }}
                    </button>
                    <button v-else-if="!readOnly && mc.exception && mc.exception.status === 'Requested'"
                      class="text-ink-blue-3 hover:underline text-xs"
                      @click="withdrawException(mc)">
                      {{ __('Withdraw request') }}
                    </button>
                    <span v-else class="text-xs text-ink-gray-4">—</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else class="text-sm text-ink-gray-4">{{ __('No mandatory courses defined') }}</div>
        </div>

        <!-- Mandatory Courses Table: Per-Emphasis Track Requirements -->
        <div v-for="emph in audit.data.emphases" :key="'track-' + emph.emphasis_track" class="mb-6">
          <h3 class="text-md font-semibold text-ink-gray-7 mb-1">
            {{ __('Track Requirements') }}: {{ emph.track_name }}
          </h3>
          <p class="text-xs text-ink-gray-4 mb-3 italic">
            {{ __('Courses mandatory for both the program and this emphasis are shown here only.') }}
          </p>
          <div v-if="trackMandatoryCourses(emph.emphasis_track).length">
            <table class="w-full text-sm">
              <thead>
                <tr class="border-b text-left text-ink-gray-6">
                  <th class="py-2 px-3 font-medium">{{ __('Course') }}</th>
                  <th class="py-2 px-3 font-medium">{{ __('Credits') }}</th>
                  <th class="py-2 px-3 font-medium">{{ __('Status') }}</th>
                  <th class="py-2 px-3 font-medium">{{ __('Grade') }}</th>
                  <th class="py-2 px-3 font-medium">{{ __('Action') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="mc in trackMandatoryCourses(emph.emphasis_track)" :key="mc.course" class="border-b">
                  <td class="py-2 px-3">{{ mc.course_name }}</td>
                  <td class="py-2 px-3">{{ formatCredits(mc.credits) }}</td>
                  <td class="py-2 px-3">
                    <Badge :theme="statusTheme(mc.status)" :label="mc.status" />
                    <div v-if="exceptionNote(mc)" class="text-xs text-ink-gray-5 mt-1">
                      {{ exceptionNote(mc) }}
                    </div>
                    <div v-if="mc.transfer" class="mt-1">
                      <Badge theme="blue" :label="__('Transfer')" />
                      <div class="text-xs text-ink-gray-5 mt-1">{{ transferNote(mc.transfer) }}</div>
                    </div>
                  </td>
                  <td class="py-2 px-3">{{ mc.grade_code }}</td>
                  <td class="py-2 px-3">
                    <button v-if="canRequestException(mc)"
                      class="text-ink-blue-3 hover:underline text-xs"
                      @click="openExceptionDialog(mc)">
                      {{ __('Request substitution or waiver') }}
                    </button>
                    <button v-else-if="!readOnly && mc.exception && mc.exception.status === 'Requested'"
                      class="text-ink-blue-3 hover:underline text-xs"
                      @click="withdrawException(mc)">
                      {{ __('Withdraw request') }}
                    </button>
                    <span v-else class="text-xs text-ink-gray-4">—</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Leveling (decisions/117 §2): a Required course not yet passed blocks graduation -->
        <div v-if="audit.data.leveling && audit.data.leveling.length" class="mb-6">
          <h3 class="text-md font-semibold text-ink-gray-7 mb-1">{{ __('Leveling') }}</h3>
          <p class="text-xs text-ink-gray-4 mb-3 italic">
            {{ __("Leveling courses don't count toward the degree. A required one must be passed before you graduate.") }}
          </p>
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b text-left text-ink-gray-6">
                <th class="py-2 px-3 font-medium">{{ __('Item') }}</th>
                <th class="py-2 px-3 font-medium">{{ __('Kind') }}</th>
                <th class="py-2 px-3 font-medium">{{ __('Status') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(row, i) in audit.data.leveling" :key="'lvl-' + i" class="border-b">
                <td class="py-2 px-3">
                  {{ row.label }}
                  <span v-if="row.required" class="text-xs text-ink-red-3 ml-1">*</span>
                </td>
                <td class="py-2 px-3 text-xs text-ink-gray-5">{{ __(row.kind) }}</td>
                <td class="py-2 px-3">
                  <Badge :theme="row.blocking ? 'orange' : statusTheme(row.status)" :label="__(row.status)" />
                  <span v-if="row.score != null" class="text-xs text-ink-gray-5 ml-2">{{ __('Score') }}: {{ row.score }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Other courses (decisions/117 §5): what isn't listed under the requirements -->
        <div v-if="audit.data.other_courses && audit.data.other_courses.length" class="mb-6">
          <h3 class="text-md font-semibold text-ink-gray-7 mb-1">{{ __('Other Courses') }}</h3>
          <p class="text-xs text-ink-gray-4 mb-3 italic">
            {{ __('Courses not listed under the requirements above. Electives make up the elective credits.') }}
          </p>
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b text-left text-ink-gray-6">
                <th class="py-2 px-3 font-medium">{{ __('Course') }}</th>
                <th class="py-2 px-3 font-medium">{{ __('Credits') }}</th>
                <th class="py-2 px-3 font-medium">{{ __('Status') }}</th>
                <th class="py-2 px-3 font-medium">{{ __('Grade') }}</th>
                <th class="py-2 px-3 font-medium">{{ __('Counts toward') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="oc in audit.data.other_courses" :key="'other-' + oc.course" class="border-b">
                <td class="py-2 px-3">
                  {{ oc.course_name }}
                  <div v-if="oc.transfer" class="mt-1">
                    <Badge theme="blue" :label="__('Transfer')" />
                    <div class="text-xs text-ink-gray-5 mt-1">{{ transferNote(oc.transfer) }}</div>
                  </div>
                </td>
                <td class="py-2 px-3">{{ formatCredits(oc.credits) }}</td>
                <td class="py-2 px-3"><Badge :theme="statusTheme(oc.status)" :label="__(oc.status)" /></td>
                <td class="py-2 px-3">{{ oc.grade_code || '' }}</td>
                <td class="py-2 px-3 text-xs" :class="oc.counts_toward ? 'text-ink-gray-7' : 'text-ink-gray-5 italic'">
                  {{ countsTowardLabel(oc) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Sections other apps add (title, items with label/status/detail) -->
        <div v-for="(section, i) in audit.data.extra_sections || []" :key="'extra-' + i" class="mb-6">
          <h3 class="text-md font-semibold text-ink-gray-7 mb-1">{{ section.title }}</h3>
          <p v-if="section.description" class="text-xs text-ink-gray-5 mb-3">{{ section.description }}</p>
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b text-left text-ink-gray-6">
                <th v-for="col in section.columns" :key="col" class="py-2 px-3 font-medium">{{ col }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(item, j) in section.items" :key="j" class="border-b">
                <td class="py-2 px-3">
                  {{ item.label }}
                  <div v-if="item.detail" class="text-xs text-ink-gray-5">{{ item.detail }}</div>
                </td>
                <td class="py-2 px-3">{{ item.level || '—' }}</td>
                <td class="py-2 px-3">
                  <Badge :theme="item.met ? 'green' : item.status_theme || 'gray'" :label="item.status" />
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Graduation Requirements (non-course evidence) -->
        <div v-if="hasGradRequirements" class="mb-6">
          <h3 class="text-md font-semibold text-ink-gray-7 mb-1">
            {{ __('Graduation Requirements') }}
          </h3>
          <p v-if="audit.data.expected_graduation_date" class="text-xs text-ink-gray-4 mb-3 italic">
            {{ __('Expected graduation') }}: {{ audit.data.expected_graduation_date }}
          </p>

          <!-- Choices of Graduation Requirements: 'Choose Option' umbrellas + multi-type culminating projects -->
          <div v-if="gradChoices.length" class="mb-4 rounded-md border border-outline-gray-2 bg-surface-gray-1 px-3 py-2">
            <p class="text-xs font-semibold text-ink-gray-6 mb-1.5">
              {{ __('Choices of Graduation Requirements') }}
            </p>
            <div
              v-for="c in gradChoices"
              :key="'choice-' + c.name"
              class="flex items-center justify-between gap-3 py-1 text-sm"
            >
              <span class="text-ink-gray-7">{{ c.requirement_name || c.name }}</span>
              <span class="flex items-center gap-2 shrink-0">
                <Badge
                  :theme="c.choice_pending ? 'orange' : 'green'"
                  :label="c.choice_pending ? __('Pending') : __('Made')"
                />
                <span class="text-ink-gray-6">{{ c.choice_pending ? '—' : (c.chosen_label || '—') }}</span>
                <Button v-if="canChoose(c)" size="sm" @click="openChoiceDialog(c)">
                  {{ __('Choose') }}
                </Button>
                <span v-else-if="c.choice_pending" class="text-xs text-ink-gray-5">
                  {{ __('Assigned by the registrar') }}
                </span>
              </span>
            </div>
          </div>

          <table class="w-full text-sm">
            <thead>
              <tr class="border-b text-left text-ink-gray-6">
                <th class="py-2 px-3 font-medium">{{ __('Requirement') }}</th>
                <th class="py-2 px-3 font-medium">{{ __('Type') }}</th>
                <th class="py-2 px-3 font-medium">{{ __('Status') }}</th>
                <th class="py-2 px-3 font-medium">{{ __('Due') }}</th>
                <th class="py-2 px-3 font-medium">{{ __('Action') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="req in activeGradRequirements" :key="req.name" class="border-b">
                <td class="py-2 px-3">
                  {{ requirementDisplayName(req) }}
                  <span v-if="req.mandatory" class="text-xs text-ink-red-3 ml-1">*</span>
                  <div v-if="req.ordination_track" class="text-xs text-ink-gray-5">
                    {{ __('Ordination: {0}', [req.ordination_track]) }}
                  </div>
                </td>
                <td class="py-2 px-3 text-xs text-ink-gray-5">{{ req.requirement_type }}</td>
                <td class="py-2 px-3">
                  <Badge :theme="statusTheme(req.status)" :label="req.status" />
                  <template v-if="isAttendanceRequirement(req)">
                    <div v-if="req.attendance_measure === 'Percentage'" class="text-xs text-ink-gray-5 mt-1">
                      {{ __('{0}% (target {1}%)', [req.attendance_rate || 0, req.required_percentage || 0]) }}
                      <span v-if="req.percentage_period === 'Each term'">{{ __('each term') }}</span>
                      <div v-if="req.term_rates" class="whitespace-pre-line">{{ req.term_rates }}</div>
                    </div>
                    <div v-else class="text-xs text-ink-gray-5 mt-1">
                      {{ req.attended_count || 0 }} / {{ req.required_count || 0 }}
                    </div>
                  </template>
                </td>
                <td class="py-2 px-3 text-xs text-ink-gray-5">{{ req.due_date || '—' }}</td>
                <td class="py-2 px-3">
                  <button v-if="canChoose(req)"
                    class="text-ink-blue-3 hover:underline text-xs"
                    @click="openChoiceDialog(req)">
                    {{ __('Choose') }}
                  </button>
                  <button v-else-if="!req.linked_doc && canStartRecommendation(req)"
                    class="text-ink-blue-3 hover:underline text-xs"
                    @click="openRecommendationDialog(req)">
                    {{ __('Request Recommendation') }}
                  </button>
                  <button v-else-if="!req.linked_doc && canStartProject(req)"
                    class="text-ink-blue-3 hover:underline text-xs"
                    @click="openProjectDialog(req)">
                    {{ __('Start Project') }}
                  </button>
                  <button v-else-if="canCheckInChapel(req)"
                    class="text-ink-blue-3 hover:underline text-xs"
                    @click="openChapelDialog(req)">
                    {{ __('Check in') }}
                  </button>
                  <FileUploader v-else-if="canStudentUpload(req)"
                    :upload-args="{ folder: 'Home/Attachments', private: 1 }"
                    :validate-file="validateFileSize"
                    @success="(file) => onStudentEvidenceUploaded(req, file)">
                    <template #default="{ openFileSelector }">
                      <button class="text-ink-blue-3 hover:underline text-xs" @click="openFileSelector">
                        {{ __('Submit Evidence') }}
                      </button>
                    </template>
                  </FileUploader>
                  <span v-else class="text-xs text-ink-gray-4">—</span>
                </td>
              </tr>
            </tbody>
          </table>

          <details v-if="pendingGradRequirements.length" class="mt-3">
            <summary class="text-xs text-ink-gray-5 cursor-pointer">
              {{ __('Pending requirements not yet active') }} ({{ pendingGradRequirements.length }})
            </summary>
            <ul class="mt-2 text-xs text-ink-gray-5 ml-4 list-disc">
              <li v-for="req in pendingGradRequirements" :key="req.name">
                {{ requirementDisplayName(req) }}
                <span v-if="req.due_date" class="text-ink-gray-4">— {{ __('due') }} {{ req.due_date }}</span>
              </li>
            </ul>
          </details>
        </div>

        <!-- Pending Payments (across all payers on this enrollment) -->
        <div v-if="unpaidInvoices.data && unpaidInvoices.data.length" class="mb-6">
          <h3 class="text-md font-semibold text-ink-gray-7 mb-1">
            {{ __('Pending Payments') }}
          </h3>
          <p class="text-xs text-ink-gray-4 mb-3 italic">
            {{ __('Most schools require all fees to be paid before graduation. You can only pay invoices addressed to you on the Fees page; other payers must settle their own.') }}
          </p>
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b text-left text-ink-gray-6">
                <th class="py-2 px-3 font-medium">{{ __('Payer') }}</th>
                <th class="py-2 px-3 font-medium">{{ __('Unpaid Invoices') }}</th>
                <th class="py-2 px-3 font-medium text-right">{{ __('Total Unpaid') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in unpaidInvoices.data" :key="row.customer" class="border-b">
                <td class="py-2 px-3">{{ row.customer }}</td>
                <td class="py-2 px-3 text-xs text-ink-gray-5">
                  <span v-for="(inv, idx) in row.invoices" :key="inv.name">
                    <span class="text-ink-gray-7">{{ inv.name }}</span>
                    <span class="text-ink-gray-4"> ({{ inv.source }})</span><span v-if="idx < row.invoices.length - 1">, </span>
                  </span>
                </td>
                <td class="py-2 px-3 text-right font-medium text-ink-amber-3">
                  {{ formatCurrency(row.total_unpaid) }}
                </td>
              </tr>
            </tbody>
            <tfoot class="bg-surface-gray-1">
              <tr>
                <td class="px-3 py-2 font-medium text-ink-gray-7" colspan="2">{{ __('Total') }}</td>
                <td class="px-3 py-2 text-right font-medium text-ink-amber-3">
                  {{ formatCurrency(totalUnpaid) }}
                </td>
              </tr>
            </tfoot>
          </table>
        </div>
      </div>

      <div v-else-if="readOnly && audit.error">
        <MissingData :message="__('You cannot view this audit.')" />
      </div>

      <!-- No data -->
      <div v-else-if="!enrollments.loading">
        <MissingData :message="__('No program enrollment found')" />
      </div>
    </div>
  </div>
  <div v-else class="flex flex-col items-center justify-center py-20">
    <p class="text-lg font-bold text-ink-gray-5">{{ __('Program Audit is only available for Students') }}</p>
  </div>

  <!-- Request Recommendation modal -->
  <Dialog v-model="showRecDialog" :options="{ title: __('Request a Recommendation Letter') }">
    <template #body-content>
      <p v-if="recForReq" class="text-xs text-ink-gray-5 mb-3">
        {{ __('For') }}: <span class="font-medium">{{ requirementDisplayName(recForReq) }}</span>
      </p>
      <FormControl v-model="recForm.recommender_name" type="text"
        :label="__('Recommender Name')" required class="mb-3" />
      <FormControl v-model="recForm.recommender_email" type="email"
        :label="__('Recommender Email')" required class="mb-3" />
      <FormControl v-model="recForm.recommender_role" type="text"
        :label="__('Relationship (e.g. Pastor, Mentor)')" class="mb-3" />
      <p class="text-xs text-ink-gray-4 italic">
        {{ __('An email with a secure submission link will be sent to the recommender.') }}
      </p>
    </template>
    <template #actions>
      <Button @click="showRecDialog = false">{{ __('Cancel') }}</Button>
      <Button variant="solid" :loading="recSubmitting" @click="submitRecommendation">
        {{ __('Send Request') }}
      </Button>
    </template>
  </Dialog>

  <!-- Graduation Request modal -->
  <Dialog v-model="showGradRequestDialog" :options="{ title: __('File Graduation Request') }">
    <template #body-content>
      <p class="text-sm text-ink-gray-5 mb-4">
        {{ __('Confirm the name to print on your diploma. If you have changed your name (e.g. through marriage), enter the legal name you want printed.') }}
      </p>
      <FormControl v-model="gradForm.legal_name" type="text"
        :label="__('Legal Name (on diploma)')" required class="mb-3" />
      <FormControl v-model="gradForm.phonetic_name" type="text"
        :label="__('Phonetic Spelling (for ceremony)')"
        :description="__('Optional. Example: JOH-ann mar-TEEN-ess')" class="mb-3" />
      <p class="text-xs text-ink-gray-4 italic">
        {{ __('You can edit these names until your request enters Academic Review. After that, contact the registrar.') }}
      </p>
    </template>
    <template #actions>
      <Button @click="showGradRequestDialog = false">{{ __('Cancel') }}</Button>
      <Button variant="solid" :loading="gradRequestSubmitting" @click="submitGraduationRequest">
        {{ __('File Request') }}
      </Button>
    </template>
  </Dialog>

  <!-- Start Culminating Project modal -->
  <Dialog v-model="showProjectDialog" :options="{ title: __('Start Culminating Project') }">
    <template #body-content>
      <p v-if="projectForReq" class="text-xs text-ink-gray-5 mb-3">
        {{ __('For') }}: <span class="font-medium">{{ requirementDisplayName(projectForReq) }}</span>
      </p>
      <FormControl v-model="projectForm.project_title" type="text"
        :label="__('Project Title')" required class="mb-3" />
      <p v-if="projectForReq?.chosen_project_type" class="text-sm text-ink-gray-7 mb-3">
        {{ __('Type') }}: <span class="font-medium">{{ projectForReq.chosen_project_type }}</span>
      </p>
      <FormControl v-else v-model="projectForm.project_type" type="select"
        :label="__('Type')"
        :options="['Thesis', 'Capstone', 'Dissertation']" class="mb-3" />
      <FormControl v-model="projectForm.advisor" type="autocomplete"
        :label="__('Advisor')"
        :options="advisorOptions" required class="mb-3" />
      <FormControl v-model="projectForm.abstract" type="textarea"
        :label="__('Abstract (optional)')" class="mb-3" />
    </template>
    <template #actions>
      <Button @click="showProjectDialog = false">{{ __('Cancel') }}</Button>
      <Button variant="solid" :loading="projectSubmitting" @click="submitProject">
        {{ __('Create Project') }}
      </Button>
    </template>
  </Dialog>

  <!-- Requirement choice modal (decisions/026): an umbrella's option or a project type -->
  <Dialog v-model="showChoiceDialog" :options="{ title: choiceDialogTitle }">
    <template #body-content>
      <fieldset v-if="choiceForReq">
        <legend class="text-sm text-ink-gray-7 mb-3">
          {{ __('For') }}: <span class="font-medium">{{ requirementDisplayName(choiceForReq) }}</span>
        </legend>
        <div class="space-y-2">
          <label v-for="opt in choiceForReq.options" :key="opt.value"
            class="flex cursor-pointer items-center gap-2 rounded border px-3 py-2 text-sm text-ink-gray-8"
            :class="choiceValue === opt.value ? 'border-outline-blue-2 bg-surface-blue-1' : 'border-outline-gray-2'">
            <input v-model="choiceValue" type="radio" name="requirement-choice" :value="opt.value" />
            {{ opt.label }}
          </label>
        </div>
      </fieldset>
      <p class="text-xs text-ink-gray-5 mt-3">
        {{ __('Once you choose, only the registrar can change it.') }}
      </p>
    </template>
    <template #actions>
      <Button @click="showChoiceDialog = false">{{ __('Cancel') }}</Button>
      <Button variant="solid" :loading="choiceSubmitting" :disabled="!choiceValue" @click="submitChoice">
        {{ __('Confirm') }}
      </Button>
    </template>
  </Dialog>

  <!-- Chapel check-in modal -->
  <Dialog v-model="showChapelDialog" :options="{ title: __('Chapel Check-in') }">
    <template #body-content>
      <p v-if="!openChapels.length" class="text-sm text-ink-gray-5">
        {{ __('No chapel is open for check-in right now.') }}
      </p>
      <template v-else>
        <FormControl v-model="chapelForm.chapel" type="select"
          :label="__('Chapel')"
          :options="openChapels.map(c => ({ label: c.chapel_topic, value: c.name }))"
          class="mb-3" />
        <FormControl v-if="chapelStatus.data?.requires_code" v-model="chapelForm.code" type="text"
          :label="__('Check-in Code')"
          :description="__('Enter the code shown during the service.')" class="mb-3" />
      </template>
    </template>
    <template #actions>
      <Button @click="showChapelDialog = false">{{ __('Cancel') }}</Button>
      <Button v-if="openChapels.length" variant="solid" :loading="chapelSubmitting"
        @click="submitCheckIn">
        {{ __('Check in') }}
      </Button>
    </template>
  </Dialog>

  <!-- Substitution / waiver request modal (decisions/098) -->
  <Dialog v-model="showExceptionDialog" :options="{ title: __('Request a Substitution or Waiver') }">
    <template #body-content>
      <p v-if="exceptionForCourse" class="text-xs text-ink-gray-5 mb-3">
        {{ __('For') }}: <span class="font-medium">{{ exceptionForCourse.course_name }}</span>
      </p>
      <FormControl v-model="exceptionForm.kind" type="select" :label="__('Request')"
        :options="[
          { label: __('Count another course in its place'), value: 'Substitution' },
          { label: __('Waive this course'), value: 'Course Waiver' },
        ]" class="mb-3" />
      <FormControl v-if="exceptionForm.kind === 'Substitution'" v-model="exceptionForm.substitute_course"
        type="autocomplete" :label="__('Substitute Course')" :options="substituteOptions"
        :description="__('It counts once you pass it. Its credits count as its own.')" required class="mb-3" />
      <FormControl v-model="exceptionForm.reason" type="textarea" :label="__('Reason')" required class="mb-3" />
      <FileUploader
        :upload-args="{ folder: 'Home/Attachments', private: 1 }"
        :validate-file="validateFileSize"
        @success="(file) => (exceptionForm.supporting_document = file.file_url)">
        <template #default="{ openFileSelector, uploading }">
          <Button :loading="uploading" @click="openFileSelector">
            {{ exceptionForm.supporting_document ? __('Replace supporting document') : __('Attach supporting document') }}
          </Button>
        </template>
      </FileUploader>
      <p class="text-xs text-ink-gray-4 italic mt-3">
        {{ __('The registrar or your program chair will decide, and you will be notified.') }}
      </p>
    </template>
    <template #actions>
      <Button @click="showExceptionDialog = false">{{ __('Cancel') }}</Button>
      <Button variant="solid" :loading="exceptionSubmitting" @click="submitException">
        {{ __('Send Request') }}
      </Button>
    </template>
  </Dialog>
</template>

<script setup>
import { userLocale } from '@seminary/portal-shell'
import PageHeader from '@/components/PageHeader.vue'
import { Badge, Button, Dialog, FileUploader, FormControl, LoadingIndicator, call, createResource, toast } from 'frappe-ui'
import { computed, inject, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import ProgressBar from '@/components/ProgressBar.vue'
import MissingData from '@/components/MissingData.vue'
import { statusTheme } from '@/utils/statusTheme'
import { validateFileSize, formatCredits, formatDate } from '@/utils'

const user = inject('$user')
const isStudent = user.data?.is_student
const student = user.data?.student

const route = useRoute()
// ?enrollment=<PE> opens one enrollment read-only; the server lets the
// student's advisor through (decisions/127 §5).
const viewing = typeof route.query.enrollment === 'string' ? route.query.enrollment : null
const readOnly = !!viewing

const selectedPE = ref(viewing)

const enrollments = createResource({
  url: 'seminary.seminary.api.get_pgmenrollments',
  makeParams() {
    return { name: student }
  },
  onSuccess(data) {
    if (data && data.length) {
      selectedPE.value = data[0].name
    }
  },
  auto: !!student && !viewing,
})

const audit = createResource({
  url: 'seminary.seminary.api.get_program_audit',
  makeParams() {
    return { program_enrollment: selectedPE.value }
  },
  auto: !!viewing,
})

const unpaidInvoices = createResource({
  url: 'seminary.seminary.api.get_pe_unpaid_invoices',
  makeParams() {
    return { program_enrollment: selectedPE.value }
  },
  auto: false,
})

// Recent confirmed chapels + this student's Chapel Attendance progress, used to
// surface a "Check in" action on count-based Chapel Attendance requirements.
const chapelStatus = createResource({
  url: 'seminary.seminary.chapel.get_chapel_status',
  auto: !!student,
})

const openChapels = computed(() => {
  const chapels = chapelStatus.data?.chapels || []
  return chapels.filter(c => c.open_for_checkin && !c.already_checked_in)
})

watch(selectedPE, (val) => {
  if (val) {
    audit.reload()
    if (!readOnly) unpaidInvoices.reload()
  }
})

function loadAudit() {
  if (selectedPE.value) {
    audit.reload()
    if (!readOnly) unpaidInvoices.reload()
  }
}

const totalUnpaid = computed(() => {
  if (!unpaidInvoices.data) return 0
  return unpaidInvoices.data.reduce((sum, row) => sum + (row.total_unpaid || 0), 0)
})

// A free graduation request — every one on a Frappe-only seminary (no billing
// backend), and any free program — has no payment/financial stage. The portal
// then shows a single generic "Under Review" status instead of surfacing the
// specific (and financially-flavoured) workflow state to the student.
const gradReqIsFree = computed(() => !!audit.data?.graduation_request?.is_free)

function formatCurrency(value) {
  const n = Number(value || 0)
  return n.toLocaleString(userLocale(), { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const creditPercent = computed(() => {
  if (!audit.data) return 0
  const req = audit.data.effective_credits_required || 1
  return Math.round((audit.data.credits_earned / req) * 100)
})

const termPercent = computed(() => {
  if (!audit.data) return 0
  const req = audit.data.terms_required || 1
  return Math.round((audit.data.current_term / req) * 100)
})

function emphPercent(emph) {
  const req = emph.credits_required || 1
  return Math.round((emph.credits_capped / req) * 100)
}

const courseColumns = [
  { label: __('Course'), key: 'course_name', width: 2 },
  { label: __('Credits'), key: 'credits', width: 1 },
  { label: __('Status'), key: 'status', width: 1 },
  { label: __('Grade'), key: 'grade_code', width: 1 },
]

const programMandatoryCourses = computed(() => {
  if (!audit.data) return []
  return audit.data.mandatory_courses.map(mc => ({
    course: mc.course,
    course_name: mc.course_name || mc.course,
    credits: mc.credits,
    status: mc.status,
    grade_code: mc.grade_code || '',
    exception: mc.exception,
    transfer: mc.transfer,
  }))
})

function trackMandatoryCourses(emphasisTrack) {
  if (!audit.data) return []
  const emph = audit.data.emphases.find(e => e.emphasis_track === emphasisTrack)
  if (!emph || !emph.mandatory_courses) return []
  return emph.mandatory_courses.map(mc => ({
    course: mc.course,
    course_name: mc.course_name || mc.course,
    credits: mc.credits || '',
    status: mc.status,
    grade_code: mc.grade_code || '',
    exception: mc.exception,
    transfer: mc.transfer,
  }))
}

// A transfer row's source (decisions/117 §4): partner school, its course code, its term.
function transferNote(transfer) {
  return [transfer.partner_name, transfer.source_course_code, transfer.source_term].filter(Boolean).join(' · ')
}

function countsTowardLabel(oc) {
  if (oc.leveling) return __("Doesn't count toward the degree")
  if (oc.counts_toward === 'Elective') return __('Electives')
  return oc.counts_toward || '—'
}

// Limits (decisions/117 §3): GPA and transfer credits as numbers, the graduate-by date as a date.
function limitValue(limit) {
  if (limit.key === 'gpa') return `${Number(limit.value || 0).toFixed(2)} / ${limit.limit}`
  if (limit.key === 'transfer') return `${formatCredits(limit.value)} / ${formatCredits(limit.limit)}`
  return formatDate(limit.value)
}

function limitClass(limit) {
  if (limit.state === 'over') return 'text-ink-red-3'
  if (limit.state === 'warn') return 'text-ink-amber-3'
  return 'text-ink-gray-8'
}

const hasGradRequirements = computed(
  () => audit.data && audit.data.graduation_requirements && audit.data.graduation_requirements.length > 0
)

const showGradRequestSection = computed(() => {
  if (readOnly) return false
  if (!audit.data || !audit.data.students_can_request_graduation) return false
  // Show when there's an active request, OR the student is currently a candidate.
  return Boolean(audit.data.graduation_request) || Boolean(audit.data.grad_candidate)
})

// Three-state eligibility banner:
//  - Eligible: passed everything (graduation_eligible)
//  - Conditionally Eligible: candidate (enrolled in final courses) but not yet passed
//  - Not Yet Eligible: neither
const eligibilityBannerLabel = computed(() => {
  if (!audit.data) return ''
  if (audit.data.graduation_eligible) return __('Eligible for Graduation')
  if (audit.data.grad_candidate) return __('Conditionally Eligible for Graduation')
  return __('Not Yet Eligible for Graduation')
})

const eligibilityBannerClass = computed(() => {
  if (!audit.data) return ''
  if (audit.data.graduation_eligible) return 'bg-surface-green-1 text-ink-green-3'
  if (audit.data.grad_candidate) return 'bg-surface-blue-1 text-ink-blue-3'
  return 'bg-surface-amber-2 text-ink-amber-3'
})

const firstUnpaidInvoice = computed(() => {
  const gr = audit.data?.graduation_request
  if (!gr || !gr.sales_invoices) return null
  return gr.sales_invoices.find(si => Number(si.outstanding_amount) > 0) || gr.sales_invoices[0]
})

const gradRequestSubmitting = ref(false)
const showGradRequestDialog = ref(false)
const gradForm = reactive({ legal_name: '', phonetic_name: '' })

function openGradRequestDialog() {
  if (!selectedPE.value) return
  gradForm.legal_name = audit.data?.student_name || ''
  gradForm.phonetic_name = audit.data?.student_phonetic_name || ''
  showGradRequestDialog.value = true
}

async function submitGraduationRequest() {
  const legal = (gradForm.legal_name || '').trim()
  if (!legal) {
    toast.error(__('Legal name is required'))
    return
  }
  gradRequestSubmitting.value = true
  try {
    await call('seminary.seminary.api.create_graduation_request', {
      program_enrollment: selectedPE.value,
      legal_name_at_graduation: legal,
      phonetic_name: (gradForm.phonetic_name || '').trim() || null,
    })
    toast.success(__('Graduation Request created.'))
    showGradRequestDialog.value = false
    audit.reload()
  } catch (err) {
    toast.error(err.message || __('Could not create the Graduation Request.'))
  } finally {
    gradRequestSubmitting.value = false
  }
}

const activeGradRequirements = computed(() => {
  if (!audit.data) return []
  // Suppress umbrella rows — they appear in the Choices section above; the
  // chosen option's own (spawned) row carries the actual requirement.
  return audit.data.graduation_requirements.filter(
    r => r.active && r.requirement_type !== 'Choose Option'
  )
})

const gradChoices = computed(() => {
  if (!audit.data) return []
  return (audit.data.graduation_requirements || []).filter(r => r.has_choice)
})

const pendingGradRequirements = computed(() => {
  if (!audit.data) return []
  return audit.data.graduation_requirements.filter(r => !r.active)
})

function requirementDisplayName(req) {
  let name = req.requirement_name
  // Show the chosen Culminating Project Type inline (display only) e.g. "… (Thesis)".
  if (req.link_doctype === 'Culminating Project' && req.chosen_project_type) {
    name = `${name} (${req.chosen_project_type})`
  }
  if ((req.slot_index || 1) > 1) {
    return `${name} (${req.slot_index})`
  }
  return name
}

function canStudentUpload(req) {
  if (readOnly) return false
  if (req.requirement_type !== 'Manual Verification') return false
  if (req.status === 'Fulfilled' || req.status === 'Waived') return false
  return true
}

function canStartRecommendation(req) {
  if (readOnly) return false
  return (
    req.requirement_type === 'Linked Document' &&
    req.link_doctype === 'Recommendation Letter' &&
    !req.linked_doc &&
    req.status !== 'Waived'
  )
}

async function onStudentEvidenceUploaded(req, file) {
  try {
    await call('seminary.seminary.graduation.submit_student_evidence', {
      program_enrollment: audit.data.program_enrollment,
      sgr_name: req.name,
      attachment_url: file.file_url,
    })
    toast.success(__('Evidence submitted'))
    audit.reload()
  } catch (e) {
    toast.error(e.message || __('Failed to submit evidence'))
  }
}

function isAttendanceRequirement(req) {
  return ['Chapel Attendance', 'Cohort Meeting Attendance'].includes(req.requirement_type)
}

function canCheckInChapel(req) {
  if (readOnly) return false
  return (
    req.requirement_type === 'Chapel Attendance' &&
    req.status !== 'Fulfilled' &&
    req.status !== 'Waived' &&
    openChapels.value.length > 0
  )
}

const showChapelDialog = ref(false)
const chapelSubmitting = ref(false)
const chapelForm = reactive({ chapel: null, code: '' })

function openChapelDialog() {
  chapelForm.chapel = openChapels.value[0]?.name || null
  chapelForm.code = ''
  showChapelDialog.value = true
}

async function submitCheckIn() {
  if (!chapelForm.chapel) {
    toast.error(__('Select a chapel'))
    return
  }
  chapelSubmitting.value = true
  try {
    await call('seminary.seminary.chapel.check_in', {
      chapel: chapelForm.chapel,
      code: chapelForm.code || null,
    })
    toast.success(__('Checked in'))
    showChapelDialog.value = false
    chapelStatus.reload()
    audit.reload()
  } catch (e) {
    toast.error(e.message || __('Failed to check in'))
  } finally {
    chapelSubmitting.value = false
  }
}

const showRecDialog = ref(false)
const recForReq = ref(null)
const recSubmitting = ref(false)
const recForm = reactive({ recommender_name: '', recommender_email: '', recommender_role: '' })

function openRecommendationDialog(req) {
  recForReq.value = req
  recForm.recommender_name = ''
  recForm.recommender_email = ''
  recForm.recommender_role = ''
  showRecDialog.value = true
}

async function submitRecommendation() {
  if (!recForm.recommender_name || !recForm.recommender_email) {
    toast.error(__('Recommender name and email are required'))
    return
  }
  recSubmitting.value = true
  try {
    await call('seminary.seminary.graduation.start_recommendation_letter', {
      program_enrollment: audit.data.program_enrollment,
      sgr_name: recForReq.value.name,
      recommender_name: recForm.recommender_name,
      recommender_email: recForm.recommender_email,
      recommender_role: recForm.recommender_role,
    })
    toast.success(__('Request sent to recommender'))
    showRecDialog.value = false
    audit.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || e.message || __('Failed to send request'))
  } finally {
    recSubmitting.value = false
  }
}

// A pending choice the student makes here (decisions/026). A made choice is
// locked: changing it replaces the spawned requirement, so it's the registrar's.
function canChoose(req) {
  if (readOnly) return false
  return Boolean(req.student_choice && req.choice_pending && req.options?.length)
}

const showChoiceDialog = ref(false)
const choiceForReq = ref(null)
const choiceValue = ref(null)
const choiceSubmitting = ref(false)

const isProjectTypeChoice = (req) => req?.requirement_type !== 'Choose Option'

const choiceDialogTitle = computed(() =>
  isProjectTypeChoice(choiceForReq.value) ? __('Choose a Project Type') : __('Choose an Option')
)

function openChoiceDialog(req) {
  choiceForReq.value = req
  choiceValue.value = null
  showChoiceDialog.value = true
}

async function submitChoice() {
  const req = choiceForReq.value
  if (!req || !choiceValue.value) return
  choiceSubmitting.value = true
  try {
    if (isProjectTypeChoice(req)) {
      await call('seminary.seminary.graduation.choose_project_type', {
        program_enrollment: audit.data.program_enrollment,
        sgr_name: req.name,
        culminating_project_type: choiceValue.value,
      })
    } else {
      await call('seminary.seminary.graduation.choose_requirement_option', {
        program_enrollment: audit.data.program_enrollment,
        sgr_name: req.name,
        chosen_grad_req_item: choiceValue.value,
      })
    }
    toast.success(__('Choice saved'))
    showChoiceDialog.value = false
    audit.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || e.message || __('Could not save the choice'))
  } finally {
    choiceSubmitting.value = false
  }
}

function canStartProject(req) {
  if (readOnly) return false
  return (
    req.requirement_type === 'Linked Document' &&
    req.link_doctype === 'Culminating Project' &&
    !req.linked_doc &&
    !req.choice_pending &&
    req.status !== 'Waived'
  )
}

const showProjectDialog = ref(false)
const projectForReq = ref(null)
const projectSubmitting = ref(false)
const projectForm = reactive({ project_title: '', project_type: 'Thesis', advisor: null, abstract: '' })
const advisorOptions = ref([])

const instructors = createResource({
  url: 'frappe.client.get_list',
  makeParams() {
    return { doctype: 'Instructor', fields: ['name', 'instructor_name'], limit_page_length: 0 }
  },
  onSuccess(data) {
    advisorOptions.value = (data || []).map(i => ({ label: i.instructor_name || i.name, value: i.name }))
  },
  auto: false,
})

function openProjectDialog(req) {
  projectForReq.value = req
  projectForm.project_title = ''
  projectForm.project_type = 'Thesis'
  projectForm.advisor = null
  projectForm.abstract = ''
  if (!instructors.data) instructors.fetch()
  showProjectDialog.value = true
}

async function submitProject() {
  if (!projectForm.project_title || !projectForm.advisor) {
    toast.error(__('Project title and advisor are required'))
    return
  }
  projectSubmitting.value = true
  try {
    const advisorValue = typeof projectForm.advisor === 'object'
      ? projectForm.advisor.value
      : projectForm.advisor
    await call('seminary.seminary.graduation.start_culminating_project', {
      program_enrollment: audit.data.program_enrollment,
      sgr_name: projectForReq.value.name,
      project_title: projectForm.project_title,
      project_type: projectForm.project_type,
      advisor: advisorValue,
      abstract: projectForm.abstract,
    })
    toast.success(__('Project created'))
    showProjectDialog.value = false
    audit.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || e.message || __('Failed to create project'))
  } finally {
    projectSubmitting.value = false
  }
}
// Course substitutions and waivers (decisions/098)
const SATISFIED = ['Completed', 'Exempt', 'Waived']

function exceptionNote(mc) {
  const ex = mc.exception
  if (!ex) return ''
  const sub = ex.substitute_course_name || ex.substitute_course
  if (ex.status === 'Requested') {
    return ex.kind === 'Substitution'
      ? __('Substitution requested: {0}', [sub])
      : __('Waiver requested')
  }
  if (ex.kind === 'Course Waiver') return __('Waived: {0}', [ex.reason])
  return mc.status === 'Completed'
    ? __('Satisfied by {0} (substitution)', [sub])
    : __('To be satisfied by {0}', [sub])
}

function canRequestException(mc) {
  if (readOnly) return false
  return !mc.exception && !SATISFIED.includes(mc.status) && !!audit.data?.active
}

const showExceptionDialog = ref(false)
const exceptionForCourse = ref(null)
const exceptionSubmitting = ref(false)
const exceptionForm = reactive({ kind: 'Substitution', substitute_course: null, reason: '', supporting_document: null })
const substituteOptions = ref([])

function openExceptionDialog(mc) {
  exceptionForCourse.value = mc
  Object.assign(exceptionForm, { kind: 'Substitution', substitute_course: null, reason: '', supporting_document: null })
  call('seminary.seminary.exceptions.substitute_options', { program_enrollment: selectedPE.value })
    .then((rows) => {
      substituteOptions.value = (rows || []).map(r => ({ label: r.course_name || r.name, value: r.name }))
    })
  showExceptionDialog.value = true
}

async function submitException() {
  const substitute = typeof exceptionForm.substitute_course === 'object'
    ? exceptionForm.substitute_course?.value
    : exceptionForm.substitute_course
  if (exceptionForm.kind === 'Substitution' && !substitute) {
    toast.error(__('Choose the substitute course'))
    return
  }
  if (!(exceptionForm.reason || '').trim()) {
    toast.error(__('A reason is required'))
    return
  }
  exceptionSubmitting.value = true
  try {
    await call('seminary.seminary.exceptions.request', {
      program_enrollment: selectedPE.value,
      kind: exceptionForm.kind,
      reason: exceptionForm.reason,
      required_course: exceptionForCourse.value.course,
      substitute_course: exceptionForm.kind === 'Substitution' ? substitute : null,
      supporting_document: exceptionForm.supporting_document,
    })
    toast.success(__('Request sent'))
    showExceptionDialog.value = false
    audit.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || e.message || __('Could not send the request'))
  } finally {
    exceptionSubmitting.value = false
  }
}

async function withdrawException(mc) {
  try {
    await call('seminary.seminary.exceptions.withdraw', { name: mc.exception.name })
    toast.success(__('Request withdrawn'))
    audit.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || e.message || __('Could not withdraw the request'))
  }
}
</script>
