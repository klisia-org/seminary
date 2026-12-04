<template>
	<PartnerHeader :title="__('Our People')">
		<template #actions>
			<Button variant="solid" @click="list?.openCreate()">{{ __('Create contact') }}</Button>
		</template>
	</PartnerHeader>

	<!-- The list is shared with other portals (privatedocs p035). -->
	<PartnerPeopleList ref="list" :org="activeOrg" class="mx-auto w-full max-w-3xl px-3 sm:px-5" />
</template>

<script setup>
import PartnerHeader from '@/components/PartnerHeader.vue'
import { ref } from 'vue'
import { Button } from 'frappe-ui'
import { PartnerPeopleList } from '@seminary/portal-shell/people'
import { usePartnerOrg } from '@/composables/usePartnerOrg'

const { activeOrg } = usePartnerOrg()
const list = ref(null)
</script>
