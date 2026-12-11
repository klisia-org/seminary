<template>
	<!-- p031: the preferences page reached from an email link, without signing in. -->
	<div class="min-h-screen bg-surface-gray-1 px-4 py-10">
		<div class="mx-auto max-w-2xl rounded-lg bg-surface-white p-6 shadow">
			<h1 class="mb-2 text-xl font-bold text-ink-gray-8">{{ __('What we may send you, and where') }}</h1>

			<div v-if="prefs.loading && !prefs.data" class="flex justify-center py-12">
				<LoadingIndicator class="h-8 w-8" />
			</div>

			<div v-else-if="prefs.error || !token">
				<p class="mb-4 text-sm text-ink-gray-7">
					{{ __('This link is invalid or has expired. Enter your email address and we will send you a new one.') }}
				</p>
				<form v-if="!requested" class="flex flex-wrap items-end gap-2" @submit.prevent="requestLink">
					<div class="flex flex-1 flex-col gap-1">
						<label for="preference-link-email" class="text-sm text-ink-gray-7">{{ __('Email address') }}</label>
						<input id="preference-link-email" v-model="email" type="email" required autocomplete="email"
							class="w-full rounded-md border-outline-gray-2 bg-surface-white text-sm text-ink-gray-8" />
					</div>
					<PublicFormGuard ref="guard" form="preference-link" class="w-full" />
					<Button type="submit" variant="solid" :loading="requesting.loading" :label="__('Send me a link')" />
				</form>
				<p v-else class="text-sm text-ink-green-3" role="status">
					{{ __('If that address is on our records, a new link is on its way.') }}
				</p>
			</div>

			<div v-else-if="prefs.data">
				<p class="mb-2 text-sm text-ink-gray-7">
					{{ __('Hello {0}. Choose what we may send you on each channel.', [prefs.data.first_name]) }}
				</p>
				<p class="mb-4 text-sm text-ink-gray-5">
					{{ __('Promotional messages, such as appeals and invitations, are only sent if you opt in. Receipts, payment notices and emergency notices are always sent.') }}
				</p>
				<ConsentGrid
					:model-value="consents"
					:channels="prefs.data.channels"
					:categories="prefs.data.categories"
					:recorded="prefs.data.recorded"
					hide-emergency
					@update:model-value="(v) => Object.assign(consents, v)"
				/>
				<div class="mt-5 flex flex-wrap items-center justify-between gap-3">
					<p class="text-xs text-ink-gray-5">
						{{ __('This link works until {0}.', [prefs.data.expires_on]) }}
					</p>
					<Button variant="solid" :loading="saving.loading" :label="__('Save')" @click="save" />
				</div>
			</div>
		</div>
	</div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { Button, LoadingIndicator, createResource, toast } from 'frappe-ui'
import { ConsentGrid } from '@seminary/portal-shell/people'
import { PublicFormGuard } from '@seminary/portal-shell'

const route = useRoute()
const token = route.query.token
const consents = reactive({})
const email = ref('')
const requested = ref(false)

function load(data) {
	for (const key of Object.keys(consents)) delete consents[key]
	for (const ch of data.channels) {
		for (const cat of data.categories) {
			consents[`${ch}::${cat}`] = data.consents[`${ch}::${cat}`] || 'Unset'
		}
	}
}

const prefs = createResource({
	url: 'seminary.seminary.preference_link.get_link_preferences',
	params: { token },
	auto: Boolean(token),
	onSuccess: load,
})

const saving = createResource({
	url: 'seminary.seminary.preference_link.update_link_preferences',
	makeParams() {
		return {
			token,
			consents: Object.entries(consents).map(([key, status]) => {
				const [channel, category] = key.split('::')
				return { channel, category, status }
			}),
		}
	},
	onSuccess(data) {
		prefs.setData(data)
		load(data)
		toast.success(__('Your choices are saved.'))
	},
	onError(err) {
		toast.error(err.messages?.[0] || __('Your choices could not be saved.'))
	},
})

const guard = ref(null)

const requesting = createResource({
	url: 'seminary.seminary.preference_link.request_link',
	makeParams: () => ({ email: email.value, ...guard.value?.values() }),
	onSuccess: () => (requested.value = true),
	onError: () => (requested.value = true),
})

function save() {
	saving.submit()
}

function requestLink() {
	requesting.submit()
}
</script>
