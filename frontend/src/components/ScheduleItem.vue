<template>
  <!-- One class meeting or one due date on My Schedule (decisions/127 §7). -->
  <div :class="compact
    ? ['mb-2 rounded border-l-2 px-2 py-1 text-xs', item.kind === 'due' ? 'border-outline-amber-2' : 'border-outline-blue-2']
    : 'flex items-start justify-between gap-3 px-3 py-2 text-sm'">
    <div class="min-w-0">
      <template v-if="item.kind === 'meeting'">
        <div class="font-medium text-ink-gray-8" :class="compact ? 'break-words' : 'truncate'">{{ item.title }}</div>
        <div class="text-ink-gray-5">
          {{ formatTime(item.from_time) }}–{{ formatTime(item.to_time) }}
          <span v-if="item.room"> · {{ item.room }}</span>
          <span v-if="item.online && !item.link"> · {{ __('Online') }}</span>
        </div>
      </template>
      <template v-else>
        <div class="font-medium text-ink-gray-8" :class="[compact ? 'break-words' : 'truncate', item.done || item.excused ? 'line-through decoration-ink-gray-4' : '']">
          {{ item.title }}
        </div>
        <div class="text-ink-gray-5">
          {{ __('Due {0}', [formatTime(dueTime)]) }} · {{ item.course_title }}
        </div>
        <div class="mt-0.5 flex flex-wrap gap-1">
          <Badge v-if="item.done" theme="green" :label="__('Turned in')" />
          <Badge v-else-if="item.excused" theme="gray" :label="__('Excused')" />
          <Badge v-if="item.extended" theme="blue" :label="__('Extended')" />
        </div>
      </template>
    </div>
    <div :class="compact ? 'mt-1' : 'shrink-0'">
      <a v-if="item.kind === 'meeting' && item.link" :href="item.link" target="_blank" rel="noopener"
        class="text-ink-blue-3 hover:underline">{{ __('Join Online') }}</a>
      <router-link v-else-if="item.kind === 'due'"
        :to="{ name: 'CourseDetail', params: { courseName: item.course_schedule } }"
        class="text-ink-blue-3 hover:underline">{{ __('Open course') }}</router-link>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Badge } from 'frappe-ui'
import dayjs from 'dayjs'
import { formatTime } from '@/utils'

const props = defineProps({
  item: { type: Object, required: true },
  compact: { type: Boolean, default: false },
})

const dueTime = computed(() => (props.item.due_date ? dayjs(props.item.due_date).format('HH:mm') : ''))
</script>
