<template>
	<Dialog v-model="open" :options="{ title: help.label || __('Ask the help'), size: '2xl' }">
		<template #body-content>
			<div v-if="!escalating" class="flex flex-col gap-4">
				<p class="text-sm text-ink-gray-6">
					{{ __("Ask how to do something here. Please don't include names or other personal details.") }}
				</p>
				<FormControl v-model="question" type="textarea" :label="__('Your question')" :rows="3" />
				<div>
					<Button variant="solid" :label="__('Ask')" :loading="asking" :disabled="!question.trim()" @click="ask" />
				</div>
				<div v-if="answer" class="flex flex-col gap-3 rounded-lg bg-surface-gray-1 p-4" role="status">
					<p class="whitespace-pre-line text-base text-ink-gray-8">{{ answer.answer }}</p>
					<div v-if="answer.chapters?.length">
						<p class="mb-1 text-sm font-medium text-ink-gray-8">{{ __('Read more') }}</p>
						<ul class="list-disc pl-5 text-sm">
							<li v-for="c in answer.chapters" :key="c.code">
								<a v-if="c.url" :href="c.url" target="_blank" rel="noopener" class="text-ink-blue-3 hover:underline">{{ c.title }}</a>
								<span v-else>{{ c.title }}</span>
								<span class="ml-1 text-ink-gray-5">{{ c.code }}</span>
							</li>
						</ul>
					</div>
					<div v-if="answer.log && help.escalate">
						<Button :label="__('This didn\'t help')" @click="escalating = true" />
					</div>
				</div>
				<p v-if="error" class="text-sm text-ink-red-4" role="alert">{{ error }}</p>
			</div>
			<div v-else class="flex flex-col gap-4">
				<template v-if="!sent">
					<p class="text-base text-ink-gray-8">
						{{ __("Your question, the answer and this page go to support as a ticket, from:") }}
					</p>
					<p class="text-base"><strong>{{ help.name }}</strong> &lt;{{ help.email }}&gt;</p>
					<FormControl v-model="note" type="textarea" :label="__('Anything to add (optional)')" :rows="2" />
					<div class="flex gap-2">
						<Button variant="solid" :label="__('Send')" :loading="sending" @click="escalate" />
						<Button :label="__('Back')" @click="escalating = false" />
					</div>
				</template>
				<p v-else class="text-base text-ink-gray-8" role="status">
					{{ __('Sent. Support will reply to {0}.').format(help.email) }}
				</p>
				<p v-if="error" class="text-sm text-ink-red-4" role="alert">{{ error }}</p>
			</div>
		</template>
	</Dialog>
</template>

<script setup>
// The portal's help box (seminary hooks.py: `seminary_portal_help`). Seminary offers none of its
// own: an installed app names the methods to call, and this dialog only shows what they return.
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Button, Dialog, FormControl, call } from 'frappe-ui'

const props = defineProps({ help: { type: Object, required: true } })
const open = defineModel({ type: Boolean, default: false })
const route = useRoute()

const question = ref('')
const answer = ref(null)
const asking = ref(false)
const escalating = ref(false)
const note = ref('')
const sending = ref(false)
const sent = ref(false)
const error = ref('')

watch(open, (value) => {
	if (!value) return
	answer.value = null
	escalating.value = false
	sent.value = false
	error.value = ''
})

async function ask() {
	asking.value = true
	error.value = ''
	try {
		answer.value = await call(props.help.ask, { question: question.value, route: route.fullPath })
	} catch (e) {
		error.value = e?.messages?.[0] || __('The help could not answer right now.')
	} finally {
		asking.value = false
	}
}

async function escalate() {
	sending.value = true
	error.value = ''
	try {
		await call(props.help.escalate, { log: answer.value.log, note: note.value })
		sent.value = true
	} catch (e) {
		error.value = e?.messages?.[0] || __('The ticket could not be sent.')
	} finally {
		sending.value = false
	}
}
</script>
