<template>
	<!-- The inbox is shared with other portals (privatedocs p036); seminary brings its editor,
	     sanitiser, time format and upload check. -->
	<Inbox
		:can-compose="canCompose"
		:html="SafeHtml"
		:editor="RichTextEditor"
		:time-ago="timeAgo"
		:validate-file="validateFileSize"
	/>
</template>

<script setup>
import { computed, inject } from 'vue'
import { Inbox } from '@seminary/portal-shell/inbox'
import { timeAgo, validateFileSize } from '@/utils'
import RichTextEditor from '@/components/RichTextEditor.vue'
import SafeHtml from '@/components/SafeHtml.vue'

const user = inject('$user')
const canCompose = computed(() =>
	Boolean(
		user?.data?.is_student ||
			user?.data?.is_evaluator ||
			user?.data?.is_instructor ||
			user?.data?.is_moderator
	)
)
</script>
