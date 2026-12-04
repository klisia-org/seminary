<template>
  <div>
    <PageHeader :title="__('My Schedule')">
      <template #tabs>
        <PageTabs :tabs="tabs" v-model="tab" :label="__('Schedule views')" />
      </template>
    </PageHeader>

    <div class="px-3 py-4 sm:px-5 space-y-4">
      <!-- The student's advisor, one per program (decisions/127 §6). -->
      <div v-for="a in schedule.data?.advisors || []" :key="a.instructor + a.program"
        class="flex flex-wrap items-center gap-x-2 gap-y-1 rounded-md border border-outline-gray-1 bg-surface-white px-4 py-3 text-sm">
        <span class="text-ink-gray-6">{{ __('Academic advisor for {0}:', [a.program]) }}</span>
        <span class="font-medium text-ink-gray-8">{{ a.name }}</span>
        <router-link v-if="a.person" :to="{ name: 'Inbox', query: { compose: 1, recipient: a.person } }"
          class="text-ink-blue-3 hover:underline">{{ __('Send a message') }}</router-link>
      </div>

      <div class="flex items-center justify-between gap-2">
        <Button variant="subtle" size="sm" :aria-label="__('Previous week')" @click="move(-7)">
          <template #icon><ChevronLeft class="h-4 w-4" /></template>
        </Button>
        <div class="text-sm font-medium text-ink-gray-8" aria-live="polite">{{ rangeLabel }}</div>
        <div class="flex items-center gap-2">
          <Button variant="subtle" size="sm" @click="goToday">{{ __('Today') }}</Button>
          <Button variant="subtle" size="sm" :aria-label="__('Next week')" @click="move(7)">
            <template #icon><ChevronRight class="h-4 w-4" /></template>
          </Button>
        </div>
      </div>

      <div v-if="schedule.loading && !schedule.data" class="flex justify-center py-12">
        <LoadingIndicator class="w-8 h-8" />
      </div>

      <!-- Week: one column a day on wide screens, stacked on a phone. -->
      <div v-else-if="tab === 'week'" class="grid grid-cols-1 gap-2 md:grid-cols-7">
        <section v-for="day in weekDays" :key="day.iso" :aria-labelledby="'day-' + day.iso"
          class="min-h-24 rounded-md border p-2"
          :class="day.iso === todayIso ? 'border-outline-gray-4 bg-surface-gray-1' : 'border-outline-gray-1 bg-surface-white'">
          <h3 :id="'day-' + day.iso" class="mb-2 text-xs font-semibold text-ink-gray-6">{{ day.label }}</h3>
          <ScheduleItem v-for="it in itemsOn(day.iso)" :key="it.key" :item="it" compact />
          <p v-if="!itemsOn(day.iso).length" class="text-xs text-ink-gray-4">—</p>
        </section>
      </div>

      <!-- List: the next two weeks, days with something in them only. -->
      <div v-else>
        <p v-if="!listDays.length" class="text-sm text-ink-gray-5">
          {{ __('Nothing scheduled in these two weeks.') }}
        </p>
        <section v-for="day in listDays" :key="day.iso" :aria-labelledby="'list-' + day.iso" class="mb-4">
          <h3 :id="'list-' + day.iso" class="mb-1 text-sm font-semibold text-ink-gray-8">{{ day.label }}</h3>
          <div class="divide-y rounded-md border border-outline-gray-1 bg-surface-white">
            <ScheduleItem v-for="it in itemsOn(day.iso)" :key="it.key" :item="it" />
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { Button, LoadingIndicator, createResource } from 'frappe-ui'
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'
import dayjs from 'dayjs'
import { userLocale } from '@seminary/portal-shell'
import PageHeader from '@/components/PageHeader.vue'
import PageTabs from '@/components/PageTabs.vue'
import ScheduleItem from '@/components/ScheduleItem.vue'
import { useTabParam } from '@/composables/useTabParam'

const tabs = [
  { key: 'week', label: __('Week') },
  { key: 'list', label: __('List') },
]
const tab = useTabParam(computed(() => tabs.map((t) => t.key)), computed(() => 'week'))

const todayIso = dayjs().format('YYYY-MM-DD')
// Weeks start on Monday.
const monday = (d) => d.subtract((d.day() + 6) % 7, 'day').startOf('day')
const start = ref(monday(dayjs()))

const schedule = createResource({
  url: 'seminary.seminary.student_schedule.get_my_schedule',
  makeParams: () => ({
    start: start.value.format('YYYY-MM-DD'),
    end: start.value.add(13, 'day').format('YYYY-MM-DD'),
  }),
  auto: true,
})

function move(days) {
  start.value = start.value.add(days, 'day')
  schedule.reload()
}
function goToday() {
  start.value = monday(dayjs())
  schedule.reload()
}

const dayFmt = new Intl.DateTimeFormat(userLocale(), { weekday: 'short', day: 'numeric', month: 'short' })
const dayLabel = (d) => dayFmt.format(d.toDate())

const rangeLabel = computed(() => {
  const span = tab.value === 'week' ? 6 : 13
  return `${dayLabel(start.value)} – ${dayLabel(start.value.add(span, 'day'))}`
})

const items = computed(() => {
  const out = []
  for (const m of schedule.data?.meetings || []) {
    out.push({
      key: 'm-' + m.course_schedule + m.date + m.from_time,
      kind: 'meeting',
      date: m.date,
      sortKey: m.date + ' ' + (m.from_time || ''),
      title: m.title,
      course_schedule: m.course_schedule,
      from_time: m.from_time,
      to_time: m.to_time,
      room: m.room,
      link: m.link,
      online: m.online,
    })
  }
  for (const d of schedule.data?.due || []) {
    out.push({
      key: 'd-' + d.course_assess,
      kind: 'due',
      date: dayjs(d.due_date).format('YYYY-MM-DD'),
      sortKey: dayjs(d.due_date).format('YYYY-MM-DD HH:mm:ss'),
      title: d.title,
      course_title: d.course_title,
      course_schedule: d.course_schedule,
      due_date: d.due_date,
      extended: d.extended,
      excused: d.excused,
      done: d.done,
    })
  }
  // A planned feedback call or meeting (decisions/128 §6).
  for (const b of schedule.data?.debriefs || []) {
    out.push({
      key: 'b-' + b.name,
      kind: 'debrief',
      date: dayjs(b.debrief_on).format('YYYY-MM-DD'),
      sortKey: dayjs(b.debrief_on).format('YYYY-MM-DD HH:mm:ss'),
      title: b.activity_title,
      course_title: b.course_title,
      course_schedule: b.course,
      mode: b.debrief_mode,
      at: b.debrief_on,
      place: b.debrief_place,
    })
  }
  return out.sort((a, b) => a.sortKey.localeCompare(b.sortKey))
})

const byDay = computed(() => {
  const map = {}
  for (const it of items.value) (map[it.date] ||= []).push(it)
  return map
})
const itemsOn = (iso) => byDay.value[iso] || []

const weekDays = computed(() =>
  Array.from({ length: 7 }, (_, i) => {
    const d = start.value.add(i, 'day')
    return { iso: d.format('YYYY-MM-DD'), label: dayLabel(d) }
  }),
)
const listDays = computed(() =>
  Array.from({ length: 14 }, (_, i) => start.value.add(i, 'day'))
    .map((d) => ({ iso: d.format('YYYY-MM-DD'), label: dayLabel(d) }))
    .filter((d) => itemsOn(d.iso).length),
)
</script>
