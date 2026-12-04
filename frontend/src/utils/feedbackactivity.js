import { UsersRound } from 'lucide-vue-next'
import { createApp, h } from 'vue'
import AssessmentPlugin from '@/components/AssessmentPlugin.vue'
import FeedbackActivityBlock from '@/components/FeedbackActivityBlock.vue'
import translationPlugin from '../translation'
import { usersStore } from '@/stores/user'
import router from '../router'
import { FrappeUI, setConfig, frappeRequest, pageMetaPlugin } from 'frappe-ui'

// A feedback-from-others activity in a lesson (decisions/128).
export class FeedbackActivity {
	constructor({ data, api, readOnly, config }) {
		this.data = data
		this.readOnly = readOnly
		this.course = config?.course || null
		this.courseName = config?.courseName || null
		this._app = null
	}

	static get toolbox() {
		const app = createApp({
			render: () =>
				h(UsersRound, { size: 18, strokeWidth: 1.5, color: 'black' }),
		})

		const div = document.createElement('div')
		app.mount(div)

		return {
			title: __('Feedback from Others'),
			icon: div.innerHTML,
		}
	}

	static get isReadOnlySupported() {
		return true
	}

	render() {
		this.wrapper = document.createElement('div')
		if (Object.keys(this.data).length) {
			this.renderFeedbackActivity(this.data.feedback)
		} else {
			this.renderFeedbackActivityModal()
		}
		return this.wrapper
	}

	renderFeedbackActivity(feedback) {
		if (!feedback) {
			this.renderFeedbackActivityModal()
			return
		}
		if (this.readOnly) {
			const app = createApp(FeedbackActivityBlock, {
				activity: feedback,
				courseName: this.courseName,
			})
			app.use(translationPlugin)
			app.use(FrappeUI)
			app.use(router)
			const { userResource } = usersStore()
			app.provide('$user', userResource)
			app.mount(this.wrapper)
			this._app = app
			return
		}
		// Built node by node (p008 F3/F13): the docname was interpolated into an
		// `innerHTML` template, so a record named with markup wrote that markup
		// into the lesson. `textContent` has no parse step to escape out of.
		const box = document.createElement('div')
		box.className = 'border rounded-md p-10 text-center bg-surface-menu-bar mb-2'
		const label = document.createElement('span')
		label.className = 'font-medium'
		label.textContent = `${__('Feedback from Others')}: ${feedback}`
		box.appendChild(label)
		this.wrapper.replaceChildren(box)
		return
	}

	renderFeedbackActivityModal() {
		if (this.readOnly) {
			return
		}
		const app = createApp(AssessmentPlugin, {
			type: 'feedbackactivity',
			course: this.course,  // pass course to the modal component
			onAddition: (feedback) => {
				this.data.feedback = feedback
				this.renderFeedbackActivity(feedback)
			},

		})
		app.use(translationPlugin)
		app.use(FrappeUI)
		app.use(router) // Explicitly provide the router
		app.mount(this.wrapper)
	}

	destroy() {
		if (this._app) {
			this._app.unmount()
			this._app = null
		}
	}

	save(blockContent) {
		return {
			feedback: this.data.feedback,
		}
	}
}
