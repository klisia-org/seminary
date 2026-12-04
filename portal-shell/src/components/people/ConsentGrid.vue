<template>
	<div class="space-y-3">
		<fieldset
			v-for="cat in shownCategories"
			:key="cat"
			class="rounded-md border border-outline-gray-1 p-3"
		>
			<legend class="px-1 text-sm font-medium text-ink-gray-8">{{ __(cat) }}</legend>
			<div class="grid grid-cols-2 gap-3 sm:grid-cols-3">
				<div v-for="ch in channels" :key="ch" class="flex flex-col gap-1">
					<label :for="`consent-${ch}-${cat}`" class="text-xs text-ink-gray-5">{{ __(ch) }}</label>
					<select
						:id="`consent-${ch}-${cat}`"
						:value="modelValue[`${ch}::${cat}`] || 'Unset'"
						@change="set(`${ch}::${cat}`, $event.target.value)"
						class="w-full rounded-md border-outline-gray-2 bg-surface-white text-xs text-ink-gray-7 focus:ring-0"
						:disabled="cat === 'Emergency'"
						:aria-describedby="recorded[`${ch}::${cat}`] ? `consent-${ch}-${cat}-by` : undefined"
					>
						<option value="Unset">{{ __('Default') }}</option>
						<option value="Opted In">{{ __('Opted In') }}</option>
						<option value="Opted Out">{{ __('Opted Out') }}</option>
					</select>
					<!-- p031 §4: a choice someone else recorded names them, so the person can check it. -->
					<p
						v-if="recorded[`${ch}::${cat}`]"
						:id="`consent-${ch}-${cat}-by`"
						class="text-xs text-ink-amber-3"
					>
						{{ recordedLabel(recorded[`${ch}::${cat}`]) }}
					</p>
				</div>
			</div>
		</fieldset>
	</div>
</template>

<script setup>
import { computed } from 'vue'
import { __ } from '../../translation.js'

const props = defineProps({
	// channel::category -> status.
	modelValue: { type: Object, required: true },
	channels: { type: Array, required: true },
	categories: { type: Array, required: true },
	// channel::category -> {status, by, on} for choices recorded by someone else.
	recorded: { type: Object, default: () => ({}) },
	hideEmergency: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue'])

function set(key, status) {
	emit('update:modelValue', { ...props.modelValue, [key]: status })
}

const shownCategories = computed(() =>
	props.hideEmergency ? props.categories.filter((c) => c !== 'Emergency') : props.categories,
)

function recordedLabel(r) {
	return r.status === 'Opted In'
		? __('Opted in by {0} on {1}', [r.by, r.on])
		: __('Opted out by {0} on {1}', [r.by, r.on])
}
</script>
