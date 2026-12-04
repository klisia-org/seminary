<template>
	<div class="space-y-4">
		<fieldset v-for="c in criteria" :key="c.criterion_code" class="space-y-1">
			<legend class="text-sm font-medium text-ink-gray-8">{{ c.title }} *</legend>
			<p v-if="c.description" class="text-xs text-ink-gray-5">{{ c.description }}</p>
			<label v-for="lv in c.levels" :key="lv.label" class="flex items-start gap-2 text-sm text-ink-gray-8">
				<input type="radio" class="mt-1" :name="`${idPrefix}-${c.criterion_code}`" :value="lv.label"
					:checked="levels[c.criterion_code] === lv.label" @change="setLevel(c.criterion_code, lv.label)" />
				<span><strong>{{ lv.label }}</strong><template v-if="lv.descriptor">: {{ htmlToText(lv.descriptor) }}</template></span>
			</label>
		</fieldset>

		<template v-for="(q, i) in questions" :key="q.question">
			<div v-if="q.group && q.group !== questions[i - 1]?.group" class="pt-2 font-medium text-ink-gray-9">{{ q.group }}</div>
			<FormControl v-if="q.answer_type === 'Check'" type="checkbox"
				:label="q.label + (q.required ? ' *' : '')" :description="q.help"
				:modelValue="answers[q.question] === '1'" @update:modelValue="(v) => setAnswer(q.question, v ? '1' : '0')" />
			<FormControl v-else-if="q.answer_type === 'Select'" type="select"
				:label="q.label + (q.required ? ' *' : '')" :description="q.help"
				:options="[{ label: '', value: '' }, ...q.choices]"
				:modelValue="answers[q.question] || ''" @update:modelValue="(v) => setAnswer(q.question, v)" />
			<FormControl v-else :type="inputType(q.answer_type)"
				:label="q.label + (q.required ? ' *' : '')" :description="q.help"
				:modelValue="answers[q.question] || ''" @update:modelValue="(v) => setAnswer(q.question, v)" />
		</template>
	</div>
</template>

<script setup>
// Questions from the shared list and a rubric's levels, as one form (decisions/128).
import { FormControl } from 'frappe-ui'
import { htmlToText } from '@/utils'

const props = defineProps({
	questions: { type: Array, default: () => [] },
	criteria: { type: Array, default: () => [] },
	answers: { type: Object, default: () => ({}) },
	levels: { type: Object, default: () => ({}) },
	idPrefix: { type: String, default: 'fb' },
})
const emit = defineEmits(['update:answers', 'update:levels'])

const TYPES = { 'Long text': 'textarea', Date: 'date', Number: 'number', Email: 'email', Phone: 'tel' }
const inputType = (t) => TYPES[t] || 'text'
const setAnswer = (q, v) => emit('update:answers', { ...props.answers, [q]: v == null ? '' : String(v) })
const setLevel = (c, v) => emit('update:levels', { ...props.levels, [c]: v })
</script>
