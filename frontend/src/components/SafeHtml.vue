<!--
	The only component allowed to use v-html (p008 F1; enforced by
	seminary/seminary/tests/test_p008_frontend_sinks.py).

	<SafeHtml :html="doc.description" class="prose-sm" />
	<SafeHtml as="span" profile="inline" :html="row.comments" />

	Attributes (class, id, title...) fall through to the wrapper element. Keep a
	v-if on the <SafeHtml> tag itself. Profiles: see utils/sanitize.js.
-->
<template>
	<component :is="as" ref="root" v-html="clean" />
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { sanitize } from '@/utils/sanitize'
import { SITE_FILE, readCaptions } from '@/utils/embed'
import { detachStream, streamElement } from '@/utils/videoStream'

const props = defineProps({
	html: { type: [String, Number, null], default: '' },
	profile: { type: String, default: 'rich' },
	as: { type: String, default: 'div' },
})

const clean = computed(() => sanitize(props.html, props.profile))

// A video uploaded to this site may be a lecture the site streams (utils/videoStream.js): each
// one asks once, and plays its file until the stream is ready.
const root = ref(null)
const videos = () => Array.from(root.value?.querySelectorAll?.('video') || [])
const stream = () => {
	if (props.profile !== 'rich') return
	for (const el of videos()) {
		const src = el.getAttribute('src') || ''
		if (!SITE_FILE.test(src)) continue
		streamElement(el, { captions: readCaptions(el.getAttribute('data-captions')) })
	}
}
onMounted(stream)
watch(clean, () => nextTick(stream))
onBeforeUnmount(() => videos().forEach((el) => detachStream(el)))
</script>
