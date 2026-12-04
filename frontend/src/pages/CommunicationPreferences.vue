<template>
	<PageHeader :title="__('Communication Preferences')">
		<template #actions>
			<Button variant="solid" :label="__('Save')" :loading="prefs?.saving" @click="prefs?.save()" />
		</template>
	</PageHeader>

	<!-- The sections are shared with other portals (privatedocs p035). -->
	<div class="mx-auto w-full max-w-3xl p-5">
		<CommunicationPreferences ref="prefs" />
	</div>
</template>

<script setup>
import PageHeader from '@/components/PageHeader.vue'
import { ref } from 'vue'
import { Button } from 'frappe-ui'
import { CommunicationPreferences } from '@seminary/portal-shell/people'

const prefs = ref(null)
</script>
