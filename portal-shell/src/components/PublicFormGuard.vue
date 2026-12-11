<template>
	<!-- Spam checks on a public form (privatedocs p038): a hidden field, signed fields and a captcha
	     when the site has one. Read them with `values()` when sending; `reset()` after a failure. -->
	<div ref="el" />
</template>

<script setup>
import { onMounted, ref } from 'vue'

const props = defineProps({ form: { type: String, required: true } })
const el = ref(null)
let handle = null

const SCRIPT = '/assets/seminary/js/public_form_guard.js'
let loading = null

function loadScript() {
	if (window.seminaryPublicForm) return Promise.resolve()
	if (!loading) {
		loading = new Promise((resolve, reject) => {
			const tag = document.createElement('script')
			tag.src = SCRIPT
			tag.onload = resolve
			tag.onerror = reject
			document.head.appendChild(tag)
		})
	}
	return loading
}

onMounted(async () => {
	try {
		await loadScript()
		handle = await window.seminaryPublicForm.mount(el.value, props.form)
	} catch (e) {
		console.warn('[public form]', e)
	}
})

defineExpose({
	values: () => (handle ? handle.values() : {}),
	reset: () => handle?.reset(),
})
</script>
