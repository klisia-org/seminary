<template>
  <!-- privatedocs p030 §3-§5: who may receive my records, who did, and my requests. -->
  <PageHeader :title="__('My Records')" />

  <div v-if="data.loading && !data.data" class="p-5 text-ink-gray-5">{{ __('Loading...') }}</div>

  <div v-else-if="data.data && !data.data.student" class="p-5 text-ink-gray-5">
    {{ __('Records are shown here for students.') }}
  </div>

  <div v-else-if="data.data" class="mx-auto w-full max-w-4xl space-y-5 p-5">
    <section class="rounded-lg border border-outline-gray-1 bg-surface-white p-5 shadow-sm" aria-labelledby="my-requests">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h2 id="my-requests" class="text-base font-semibold text-ink-gray-8">{{ __('Requests to see or correct a record') }}</h2>
        <Button variant="solid" @click="openNew">{{ __('Open a Request') }}</Button>
      </div>
      <p class="mt-1 text-sm text-ink-gray-5">
        {{ __('You may ask to see any of your records, or to correct one you think is wrong. The registrar answers within {0} days.').format(45) }}
      </p>
      <p v-if="!requests.length" class="mt-3 text-sm text-ink-gray-5">{{ __('You have not opened a request.') }}</p>
      <table v-else class="mt-3 w-full text-sm">
        <thead>
          <tr class="border-b text-left text-ink-gray-6">
            <th scope="col" class="px-3 py-2 font-medium">{{ __('Sent') }}</th>
            <th scope="col" class="px-3 py-2 font-medium">{{ __('Request') }}</th>
            <th scope="col" class="px-3 py-2 font-medium">{{ __('Status') }}</th>
            <th scope="col" class="px-3 py-2 font-medium"><span class="sr-only">{{ __('Actions') }}</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in requests" :key="r.name" class="border-b align-top">
            <td class="px-3 py-2">{{ formatDay(r.submitted_on) }}</td>
            <td class="px-3 py-2">
              <div class="font-medium">{{ r.kind === 'Amend' ? __('Correct a record') : __('See a record') }}</div>
              <div v-if="r.record_doctype" class="text-xs text-ink-gray-5">{{ __(r.record_doctype) }} {{ r.record || '' }}</div>
              <div class="mt-1 whitespace-pre-line text-ink-gray-7">{{ r.request_text }}</div>
              <div v-if="r.answer" class="mt-2 rounded bg-surface-gray-1 p-2 whitespace-pre-line text-ink-gray-7">
                <span class="font-medium">{{ __('Answer') }}:</span> {{ r.answer }}
              </div>
              <div v-if="r.kind === 'Amend' && r.decision === 'Refused'" class="mt-1 text-xs text-ink-gray-6">
                {{ __('If you disagree, you may ask the registrar for a hearing.') }}
              </div>
            </td>
            <td class="px-3 py-2">
              <Badge :theme="theme(r)" :label="r.decision ? __(r.decision) : __(r.status)" />
              <div v-if="r.status === 'Open'" class="mt-1 text-xs text-ink-gray-6">
                {{ __('Answer due {0}').format(formatDay(r.due_on)) }}
              </div>
            </td>
            <td class="px-3 py-2 text-right">
              <Button v-if="r.status === 'Open'" size="sm" variant="ghost" @click="withdraw(r)">{{ __('Withdraw') }}</Button>
            </td>
          </tr>
        </tbody>
      </table>
    </section>

    <section class="rounded-lg border border-outline-gray-1 bg-surface-white p-5 shadow-sm" aria-labelledby="my-releases">
      <h2 id="my-releases" class="text-base font-semibold text-ink-gray-8">{{ __('Who may receive my records') }}</h2>
      <p class="mt-1 text-sm text-ink-gray-5">{{ __('Releases the registrar recorded, with your consent or on another basis the law allows.') }}</p>
      <p v-if="!releases.length" class="mt-3 text-sm text-ink-gray-5">{{ __('No releases.') }}</p>
      <ul v-else class="mt-3 divide-y divide-outline-gray-1 text-sm">
        <li v-for="r in releases" :key="r.name" class="py-2">
          <div class="font-medium text-ink-gray-8">
            {{ r.recipient_name }}<span v-if="r.recipient_organisation" class="font-normal text-ink-gray-6">, {{ r.recipient_organisation }}</span>
          </div>
          <div class="text-ink-gray-7">{{ r.record_types }}</div>
          <div class="text-xs text-ink-gray-5">
            {{ r.basis_label }} ·
            {{ r.valid_until ? __('{0} to {1}').format(formatDay(r.valid_from), formatDay(r.valid_until)) : __('From {0}').format(formatDay(r.valid_from)) }}
          </div>
          <div v-if="r.purpose" class="mt-1 whitespace-pre-line text-ink-gray-6">{{ r.purpose }}</div>
        </li>
      </ul>
    </section>

    <section class="rounded-lg border border-outline-gray-1 bg-surface-white p-5 shadow-sm" aria-labelledby="my-disclosures">
      <h2 id="my-disclosures" class="text-base font-semibold text-ink-gray-8">{{ __('Who received my records') }}</h2>
      <p class="mt-1 text-sm text-ink-gray-5">{{ __('Every time the school sent your records to someone outside it.') }}</p>
      <p v-if="!disclosures.length" class="mt-3 text-sm text-ink-gray-5">{{ __('Nothing has been disclosed.') }}</p>
      <table v-else class="mt-3 w-full text-sm">
        <thead>
          <tr class="border-b text-left text-ink-gray-6">
            <th scope="col" class="px-3 py-2 font-medium">{{ __('Date') }}</th>
            <th scope="col" class="px-3 py-2 font-medium">{{ __('Recipient') }}</th>
            <th scope="col" class="px-3 py-2 font-medium">{{ __('Records') }}</th>
            <th scope="col" class="px-3 py-2 font-medium">{{ __('Basis') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="d in disclosures" :key="d.name" class="border-b align-top">
            <td class="px-3 py-2">{{ formatDay(d.disclosed_on) }}</td>
            <td class="px-3 py-2">{{ d.recipient }}</td>
            <td class="px-3 py-2">{{ d.record_types }}</td>
            <td class="px-3 py-2">{{ d.basis_label || __('Release {0}').format(d.release || '') }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <Dialog v-model="form.show" :options="{ title: __('Open a Request') }">
      <template #body-content>
        <div class="space-y-3">
          <FormControl type="select" :label="__('I want to')" v-model="form.kind" :options="kinds" />
          <FormControl type="select" :label="__('Which kind of record')" v-model="form.record_doctype"
            :options="[{ label: __('Not one in particular'), value: '' }, ...recordDoctypes]" />
          <FormControl v-if="form.record_doctype && choices.length" type="select" :label="__('Which record')"
            v-model="form.record" :options="[{ label: __('Not one in particular'), value: '' }, ...choices]" />
          <FormControl type="textarea" :label="form.kind === 'Amend' ? __('What is wrong, and what it should say') : __('What you want to see')"
            v-model="form.request_text" />
        </div>
      </template>
      <template #actions>
        <Button variant="solid" class="w-full" :loading="form.saving" @click="submit">{{ __('Send Request') }}</Button>
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import PageHeader from '@/components/PageHeader.vue'
import { userLocale } from '@seminary/portal-shell'
import { Badge, Button, Dialog, FormControl, call, createResource, toast } from 'frappe-ui'
import { computed, ref, watch } from 'vue'

const data = createResource({ url: 'seminary.privacy.my_records', auto: true })
const requests = computed(() => data.data?.requests || [])
const releases = computed(() => data.data?.releases || [])
const disclosures = computed(() => data.data?.disclosures || [])
const recordDoctypes = computed(() => (data.data?.record_doctypes || []).map((d) => ({ label: d.label, value: d.value })))

const kinds = [
  { label: __('See a record'), value: 'Inspect' },
  { label: __('Correct a record'), value: 'Amend' },
]
const blank = () => ({ show: true, saving: false, kind: 'Inspect', record_doctype: '', record: '', request_text: '' })
const form = ref({ ...blank(), show: false })
const openNew = () => { form.value = blank() }

const choices = ref([])
watch(
  () => form.value.record_doctype,
  async (doctype) => {
    form.value.record = ''
    choices.value = []
    if (!doctype) return
    try {
      choices.value = await call('seminary.privacy.record_choices', { record_doctype: doctype })
    } catch (e) {
      choices.value = []
    }
  }
)

const theme = (r) =>
  ({ Granted: 'green', Amended: 'green', Refused: 'red' })[r.decision] || (r.status === 'Open' ? 'blue' : 'gray')
const formatDay = (value) => (value ? new Date(String(value).replace(' ', 'T')).toLocaleDateString(userLocale()) : '')

const submit = async () => {
  const f = form.value
  if (!f.request_text.trim()) {
    toast.error(__('Say what you are asking for.'))
    return
  }
  f.saving = true
  try {
    const res = await call('seminary.privacy.open_record_request', {
      kind: f.kind,
      request_text: f.request_text,
      record_doctype: f.record_doctype || null,
      record: f.record || null,
    })
    f.show = false
    toast.success(__('Request {0} sent. The answer is due by {1}.').format(res.name, formatDay(res.due_on)))
    data.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || e.message || __('Could not send the request'))
  } finally {
    f.saving = false
  }
}

const withdraw = async (r) => {
  if (!confirm(__('Withdraw request {0}?').format(r.name))) return
  try {
    await call('seminary.privacy.withdraw_record_request', { name: r.name })
    data.reload()
  } catch (e) {
    toast.error(e.messages?.[0] || e.message || __('Could not withdraw the request'))
  }
}
</script>
