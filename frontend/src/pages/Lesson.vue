<template>
	<div v-if="lesson.data" class="">
		<PageHeader>
			<template #title>
				<Breadcrumbs class="h-7" :items="breadcrumbs" />
			</template>
		</PageHeader>
		<div class="grid md:grid-cols-[70%,30%] h-screen">
			<div class="border-r pt-5 pb-10 px-5">
				<div class="flex flex-col md:flex-row md:items-center justify-between">
					<div class="text-3xl font-semibold text-ink-gray-9">
						{{ lesson.data.lesson_title }}
						<Badge v-if="lesson.data.library?.required" theme="orange" class="ml-2 align-middle"
							:title="lesson.data.library.reason">{{ __('Required by the school') }}</Badge>
					</div>
					<div class="flex items-center mt-2 md:mt-0">
						<router-link v-if="lesson.data.prev" :to="{
							name: 'Lesson',
							params: {
								courseName: courseName,
								chapterNumber: lesson.data.prev.split('.')[0],
								lessonNumber: lesson.data.prev.split('.')[1],
							},
						}">
							<Button class="mr-2">
								<template #prefix>
									<ChevronLeft class="w-4 h-4 stroke-1" />
								</template>
								<span>
									{{ __('Previous') }}
								</span>
							</Button>
						</router-link>
						<!-- One control, not a link wrapping a button (102 §9, WCAG 2.5.8). -->
						<Button v-if="user?.data?.is_moderator || is_instructor()" variant="solid" class="mr-2" :route="{
							name: 'LessonForm',
							params: {
								courseName: courseName,
								chapterNumber: props.chapterNumber,
								lessonNumber: props.lessonNumber,
							},
						}">
							{{ __('Edit') }}
						</Button>
						<router-link v-if="lesson.data.next" @click="onNextClick" :to="{
							name: 'Lesson',
							params: {
								courseName: courseName,
								chapterNumber: lesson.data.next.split('.')[0],
								lessonNumber: lesson.data.next.split('.')[1],
							},
						}">
							<Button>
								<template #suffix>
									<ChevronRight class="w-4 h-4 stroke-1" />
								</template>
								<span>
									{{ __('Next') }}
								</span>
							</Button>
						</router-link>
						<router-link v-else :to="{
							name: 'CourseDetail',
							params: { courseName: courseName },
						}">
							<Button>
								{{ __('Back to Course') }}
							</Button>
						</router-link>
					</div>
				</div>

				<div v-for="instructor in lesson.data.instructors" class="flex items-center">
					<br>



					<InstructorAvatar :instructor="instructor" size="xl" />
					<br>


				</div>
				<div v-if="
					lesson.data.instructor_content &&
					JSON.parse(lesson.data.instructor_content)?.blocks?.length > 1 &&
					(user?.data?.is_moderator || is_instructor())
				" class="bg-surface-gray-2 p-3 rounded-md mt-6">
					<div class="text-ink-gray-5 font-medium">
						{{ __('Instructor Notes') }}
					</div>
					<div id="instructor-content"
						class="ProseMirror prose prose-table:table-fixed prose-td:p-2 prose-th:p-2 prose-td:border prose-th:border prose-td:border-outline-gray-2 prose-th:border-outline-gray-2 prose-td:relative prose-th:relative prose-th:bg-surface-gray-2 prose-sm max-w-none !whitespace-normal">
					</div>
				</div>
				<div v-else-if="lesson.data.instructor_notes"
					class="ProseMirror prose prose-table:table-fixed prose-td:p-2 prose-th:p-2 prose-td:border prose-th:border prose-td:border-outline-gray-2 prose-th:border-outline-gray-2 prose-td:relative prose-th:relative prose-th:bg-surface-gray-2 prose-sm max-w-none !whitespace-normal mt-6">
					<LessonContent :content="lesson.data.instructor_notes" />
				</div>
				<!-- A locked chapter (decisions/107) sends the title and why,
				     never the content. -->
				<div v-if="lesson.data.locked" role="note"
					class="mt-5 flex items-start gap-2 rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4 text-ink-gray-7">
					<Lock class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
					<div>
						<div class="font-medium">{{ __('This lesson is not open yet') }}</div>
						<ul class="mt-1 space-y-1 text-sm">
							<li v-for="reason in lesson.data.reasons" :key="reason">{{ reason }}</li>
						</ul>
					</div>
				</div>
				<div v-if="lesson.data.due_date" class="rounded-md bg-surface-green-1 text-ink-green-3 p-2 mt-2">
					{{ __('Due: ') + new Intl.DateTimeFormat(user.data.language || 'en-US', {
						dateStyle: 'medium'
					}).format(new
						Date(lesson.data.due_date)) }}

				</div>
				<!-- Panels another installed app adds above the lesson (privatedocs p028 §2). -->
				<ExtensionPanels v-if="lesson.data.name && !lesson.data.locked" class="mt-5"
					url="seminary.seminary.extensions.lesson_panels" :params="{ lesson: lesson.data.name }" />
				<!-- decisions/110: an LTI lesson opens its tool; whatever the lesson
				     also says is shown below as usual. Before the SCORM player, so
				     the player's v-if/v-else chain stays intact. -->
				<LtiLaunch v-if="lesson.data.lti_tool" class="mt-5" :lesson="lesson.data.name" />
				<ScormGradeMapping
					v-if="lesson.data.lti_tool && (user?.data?.is_moderator || is_instructor())"
					class="mt-4"
					source="lti"
					:lesson="lesson.data.name"
				/>
				<!-- p009 §2.10: a SCO *is* a lesson, so everything around it --
				     title, outline, notes, discussions -- is unchanged. Only the
				     body is replaced. -->
				<ScormPlayer
					v-if="lesson.data.is_scorm_package"
					class="mt-5"
					:chapter="lesson.data.chapter"
					:sco="lesson.data.scorm_sco_identifier"
				/>
				<!-- p009 §2.12: a score reaches the gradebook only where staff
				     have said which criterion it answers. Below the player, so
				     an instructor previewing the package decides with it in
				     front of them. -->
				<ScormGradeMapping
					v-if="
						lesson.data.is_scorm_package &&
						lesson.data.scorm_sco_identifier &&
						(user?.data?.is_moderator || is_instructor())
					"
					class="mt-4"
					:lesson="lesson.data.name"
				/>
				<div v-else-if="lesson.data.content"
					class="ProseMirror prose prose-table:table-fixed prose-td:p-2 prose-th:p-2 prose-td:border prose-th:border prose-td:border-outline-gray-2 prose-th:border-outline-gray-2 prose-td:relative prose-th:relative prose-th:bg-surface-gray-2 prose-sm max-w-none !whitespace-normal mt-5">
					<div id="editor"></div>
				</div>
				<div v-else
					class="ProseMirror prose prose-table:table-fixed prose-td:p-2 prose-th:p-2 prose-td:border prose-th:border prose-td:border-outline-gray-2 prose-th:border-outline-gray-2 prose-td:relative prose-th:relative prose-th:bg-surface-gray-2 prose-sm max-w-none !whitespace-normal mt-5">
					<LessonContent v-if="lesson.data?.body" :content="lesson.data.body" :youtube="lesson.data.youtube" :captions="lesson.data.captions" :lesson="lesson.data.name"
						:quizId="lesson.data.quiz_id" :exam="lesson.data.exam" :assignmentID="lesson.data.assignment_id"
						:discussionID="lesson.data.discussion_id" :courseName="props.courseName" :socket="socket" />
				</div>
				<!-- 102 §6: a text version of the lesson's media, when the instructor gave one. -->
				<a v-if="lesson.data.transcript" :href="lesson.data.transcript" target="_blank" rel="noopener"
					class="mt-4 inline-flex items-center gap-1.5 text-sm text-ink-gray-7 underline">
					<FileText class="h-4 w-4" aria-hidden="true" />
					{{ __('Transcript') }}
				</a>
				<div class="mt-20">
					<Discussions v-if="allowDiscussions && lesson.data?.name" :title="__('Questions')"
						:doctype="'Course Lesson'" :docname="lesson.data.name" :key="lesson.data.name" type="multi" />
				</div>
			</div>
			<div class="sticky top-10">
				<div class="bg-surface-menu-bar py-5 px-2 border-b">
					<div class="text-lg font-semibold text-ink-gray-9">
						{{ lesson.data.lesson_title }}
					</div>
					<div v-if="user && lesson.data.membership" class="text-sm mt-4 mb-2 text-ink-gray-5">
						{{ Math.ceil(lessonProgress) }}% {{ __('completed') }}
					</div>

					<ProgressBar v-if="user && lesson.data.membership" :progress="lessonProgress" />
				</div>
				<Notes v-if="user?.data?.is_student && lesson.data.membership"
					:lesson="lesson.data.name" :courseName="courseName" />
				<CourseOutline :courseName="courseName" :key="chapterNumber"
					:getProgress="lesson.data.membership ? true : false" />
			</div>
		</div>
	</div>
</template>
<script setup>
import PageHeader from '@/components/PageHeader.vue'
import { autoDirection } from '@/utils/textDirection'
import { createResource, Badge, Breadcrumbs, Button } from 'frappe-ui'
import { computed, watch, inject, ref, onMounted, onBeforeUnmount } from 'vue'
import CourseOutline from '@/components/CourseOutline.vue'
import { useRouter, useRoute } from 'vue-router'
import { ChevronLeft, ChevronRight, FileText, GraduationCap, Lock } from 'lucide-vue-next'
import { getEditorTools, updateDocumentTitle } from '../utils'
import EditorJS from '@editorjs/editorjs'
import ExtensionPanels from '@/components/ExtensionPanels.vue'
import LessonContent from '@/components/LessonContent.vue'
import ProgressBar from '@/components/ProgressBar.vue'
import InstructorAvatar from '@/components/InstructorAvatar.vue'
import Discussions from '@/components/Discussions.vue'
import Notes from '@/components/Notes.vue'
import ScormPlayer from '@/components/ScormPlayer.vue'
import ScormGradeMapping from '@/components/ScormGradeMapping.vue'
import LtiLaunch from '@/components/LtiLaunch.vue'


const user = inject('$user')
const router = useRouter()
const route = useRoute()
const allowDiscussions = ref(false)
const editor = ref(null)
const instructorEditor = ref(null)
const lessonProgress = ref(0)
const timer = ref(0)
let timerInterval
const socket = inject('$socket')

const props = defineProps({
	courseName: {
		type: String,
		required: true,
	},
	chapterNumber: {
		type: String,
		required: true,
	},
	lessonNumber: {
		type: String,
		required: true,
	},
})

onMounted(() => {
	startTimer()
})


const lesson = createResource({
	url: 'seminary.seminary.utils.get_lesson',
	cache: ['lesson', props.courseName, props.chapterNumber, props.lessonNumber],
	makeParams(values) {
		return {
			course: props.courseName,
			chapter: values ? values.chapter : props.chapterNumber,
			lesson: values ? values.lesson : props.lessonNumber,
		}
	},
	auto: true,
	onSuccess(data) {
		// Same rule as CourseDetail: bounce only a pure student who isn't enrolled,
		// not staff who also hold the Student role.
		const isStaff = user.data?.is_moderator || user.data?.is_instructor || user.data?.is_system_manager
		if (data && user.data?.is_student && !data.membership && !isStaff) {
			router.push({ name: 'Courses' })
			return
		}
		if (Object.keys(data).length === 0) {
			router.push({
				name: 'CourseDetail',
				params: { courseName: props.courseName },
			})
			return
		}
		lessonProgress.value = data.membership?.progress

		const course = data.course_title // e.g., "BE101"
		const courseName = props.courseName 

		if (data.content)
			editor.value = renderEditor('editor', data.content, course, courseName, data.name, {
				captions: data.captions,
			})
		if (
			data.instructor_content &&
			JSON.parse(data.instructor_content)?.blocks?.length > 1
		)
			instructorEditor.value = renderEditor(
				'instructor-content',
				data.instructor_content,
				course
			)

		editor.value?.isReady.then(() => {
			checkIfDiscussionsAllowed()
		})
	},
})

const renderEditor = (holder, content, course = null,  courseName = null, lessonName = null, media = {}) => {
	// empty the holder
	if (document.getElementById(holder))
		document.getElementById(holder).innerHTML = ''
	autoDirection(document.getElementById(holder))
	return new EditorJS({
		holder: holder,
		tools: getEditorTools(course, courseName, lessonName, media),
		data: JSON.parse(content),
		readOnly: true,
		defaultBlock: 'embed', // editor adds an empty block at the top, so to avoid that added default block as embed
	})
}
const markProgress = () => {
	if (user.data && lesson.data && !lesson.data.progress && !lesson.data.locked) {
		progress.submit()
	}
}

const isInformational = computed(() =>
	!lesson.data?.quiz_id &&
	!lesson.data?.assignment_id &&
	!lesson.data?.exam &&
	!lesson.data?.discussion_id
)

const onNextClick = () => {
	if (isInformational.value && !lesson.data?.progress) {
		progress.submit()
	}
}

const progress = createResource({
	url: 'seminary.seminary.doctype.course_lesson.course_lesson.save_progress',
	makeParams() {
		return {
			lesson: lesson.data.name,
			chapter: lesson.data.chapter_name,
			course: props.courseName,
		}

	},
	onSuccess(data) {
		lessonProgress.value = data
	},
})

const breadcrumbs = computed(() => {
	let items = [{ label: __('Courses'), route: { name: 'Courses' } }]
	items.push({
		label: lesson?.data?.course_title,
		route: { name: 'CourseDetail', params: { courseName: props.courseName } },
	})
	items.push({
		label: lesson?.data?.lesson_title,
		route: {
			name: 'Lesson',
			params: {
				courseName: props.courseName,
				chapterNumber: props.chapterNumber,
				lessonNumber: props.lessonNumber,
			},
		},
	})
	return items
})

watch(
	[() => route.params.chapterNumber, () => route.params.lessonNumber],
	(
		[newChapterNumber, newLessonNumber],
		[oldChapterNumber, oldLessonNumber]
	) => {
		if (newChapterNumber || newLessonNumber) {
			editor.value = null
			instructorEditor.value = null
			allowDiscussions.value = false
			lesson.submit({
				chapter: newChapterNumber,
				lesson: newLessonNumber,
			})
			clearInterval(timerInterval)
			timer.value = 0
			startTimer()
		}
	}
)

const startTimer = () => {
	timerInterval = setInterval(() => {
		timer.value++
		if (timer.value == 30) {
			clearInterval(timerInterval)
			markProgress()
		}
	}, 1000)
}

// A reflection block completes its lesson when submitted (ADR 079 decision 4)
// and says so here, so the progress shown is not stale.
const onReflectionProgress = (event) => {
	lessonProgress.value = event.detail
	if (lesson.data) lesson.data.progress = true
}
window.addEventListener('seminary:lesson-progress', onReflectionProgress)

onBeforeUnmount(() => {
	clearInterval(timerInterval)
	window.removeEventListener('seminary:lesson-progress', onReflectionProgress)
})



const is_instructor = () => {
	let user_is_instructor = false
	if (lesson.data?.instructors) {
		lesson.data.instructors.forEach((instructor) => {
			if (!user_is_instructor && instructor.user == user.data?.name) {
				user_is_instructor = true
			}
		})
	}
	return user_is_instructor
}


const checkIfDiscussionsAllowed = () => {
	let quizPresent = false;

	// Parse the content and check for blocks
	if (lesson.data?.content) {
		try {
			const parsedContent = JSON.parse(lesson.data.content);
			//   console.log('Parsed Content:', parsedContent); // Debugging

			parsedContent.blocks?.forEach((block) => {
				// Check if the block is of type 'quiz'  and has meaningful data
				if (
					(block.type === 'quiz') &&
					block.data &&
					Object.keys(block.data).some((key) => block.data[key] !== null && block.data[key] !== '')
				) {
					quizPresent = true;
				}
			});
		} catch (error) {
			console.error('Error parsing content:', error);
		}
	}

	//   console.log('Quiz  Present:', quizPresent); // Debugging

	// Set allowDiscussions based on conditions
	if ((lesson.data?.allow_discuss === true || lesson.data?.allow_discuss === 1) && !quizPresent) {
		allowDiscussions.value = true;
	} else {
		allowDiscussions.value = false;
	}

	//   console.log('allowDiscussions:', allowDiscussions.value); // Debugging
};


const pageMeta = computed(() => {
	return {
		title: lesson.data?.lesson_title,
		description: lesson.data?.course_sc,
	}
})

updateDocumentTitle(pageMeta)
const isValidJSON = (str) => {
	try {
		JSON.parse(str);
		return true;
	} catch (e) {
		return false;
	}
}
</script>
<style>
.avatar-group {
	display: inline-flex;
	align-items: center;
}

.avatar-group .avatar {
	transition: margin 0.1s ease-in-out;
}

.lesson-content p {
	margin-bottom: 1rem;
	line-height: 1.7;
}

.lesson-content li {
	line-height: 1.7;
}

.lesson-content ol {
	list-style: auto;
	margin: revert;
	padding: 1rem;
}

.lesson-content ul {
	list-style: auto;
	padding: 1rem;
	margin: revert;
}

.lesson-content img {
	border: 1px solid theme('colors.gray.200');
	border-radius: 0.5rem;
}

.lesson-content code {
	display: block;
	overflow-x: auto;
	padding: 1rem 1.25rem;
	background: #011627;
	color: #d6deeb;
	border-radius: 0.5rem;
	margin: 1rem 0;
}

.lesson-content a {
	color: theme('colors.gray.900');
	text-decoration: underline;
	font-weight: 500;
}

.embed-tool__caption,
.cdx-simple-image__caption {
	display: none;
}

.ce-block__content {
	max-width: unset;
}

/* Read-only viewer: editorjs reserves a 300px "click here to append a block"
   zone below the last block, which is dead space in a lesson nobody can edit.
   Scope it to this page's two holders -- this <style> is NOT scoped, so the
   bare rule also landed on the lesson FORM's editor, where that zone is the
   only way to get a caret after a block with no contenteditable of its own
   (an embed, a PDF, a table, an activity). */
#editor .codex-editor__redactor,
#instructor-content .codex-editor__redactor {
	padding-bottom: 0px !important;
}

.codeBoxHolder {
	display: flex;
	flex-direction: column;
	justify-content: flex-start;
	align-items: flex-start;
}

.codeBoxTextArea {
	width: 100%;
	min-height: 30px;
	padding: 10px;
	border-radius: 2px 2px 2px 0;
	border: none !important;
	outline: none !important;
	font: 14px monospace;
}

.codeBoxSelectDiv {
	display: flex;
	flex-direction: column;
	justify-content: flex-start;
	align-items: flex-start;
	position: relative;
}

.codeBoxSelectInput {
	border-radius: 0 0 20px 2px;
	padding: 2px 26px;
	padding-top: 0;
	padding-right: 0;
	text-align: left;
	cursor: pointer;
	border: none !important;
	outline: none !important;
}

.codeBoxSelectDropIcon {
	position: absolute !important;
	left: 10px !important;
	bottom: 0 !important;
	width: unset !important;
	height: unset !important;
	font-size: 16px !important;
}

.codeBoxSelectPreview {
	display: none;
	flex-direction: column;
	justify-content: flex-start;
	align-items: flex-start;
	border-radius: 2px;
	box-shadow: 0 3px 15px -3px rgba(13, 20, 33, 0.13);
	position: absolute;
	top: 100%;
	margin: 5px 0;
	max-height: 30vh;
	overflow-x: hidden;
	overflow-y: auto;
	z-index: 10000;
}

.codeBoxSelectItem {
	width: 100%;
	padding: 5px 20px;
	margin: 0;
	cursor: pointer;
}

.codeBoxSelectItem:hover {
	opacity: 0.7;
}

.codeBoxSelectedItem {
	background-color: lightblue !important;
}

.codeBoxShow {
	display: flex !important;
}

.dark {
	color: #abb2bf;
	background-color: #282c34;
}

.light {
	color: #383a42;
	background-color: #fafafa;
}

.codeBoxTextArea {
	line-height: 1.7;
}

iframe {
	border-top: 3px solid theme('colors.gray.700');
	border-bottom: 3px solid theme('colors.gray.700');
}

.tc-table {
	border-left: 1px solid #e8e8eb;
}

/* Contain the folder widget's stacking context */
#editor [data-v-app],
.ProseMirror [data-v-app] {
	position: relative;
	z-index: 0;
	isolation: isolate;
}

/* Contain the entire editor area */
#editor {
	position: relative;
	z-index: 0;
	isolation: isolate;
}

/* Same for instructor content */
#instructor-content {
	position: relative;
	z-index: 0;
	isolation: isolate;
}

/* Contain the grid layout */
.grid.h-screen {
	isolation: isolate;
	z-index: 0;
}

/* Dialog must be above everything */
[id^="headlessui-dialog"] {
	z-index: 9999 !important;
}

.bg-surface-modal {
	z-index: 9998 !important;
}
</style>