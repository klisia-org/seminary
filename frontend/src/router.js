import { createRouter, createWebHistory } from 'vue-router'
import { usersStore } from '@/stores/user'
import { sessionStore } from '@/stores/session'
import path from 'path'


const routes = [
	{
		path: "/desk/seminary",
		name: "Desk",
		beforeEnter() {
			window.location.href = '/desk/seminary';
		},
		meta: { requiresAuth: true },
		},
  {
    path: "/fees",
    name: "Fees",
    component: () => import('@/pages/Fees.vue'),
  },
  {
    path: "/jobs",
    name: "Jobs",
    component: () => import('@/pages/Jobs.vue'),
  },
  {
    path: "/jobs/:jobName",
    name: "JobOpening",
    component: () => import('@/pages/JobOpening.vue'),
    props: true,
  },
  {
    path: "/jobs/:jobName/apply",
    name: "JobApplication",
    component: () => import('@/pages/JobApplication.vue'),
    props: true,
  },
  {
    path: "/internships",
    name: "Internships",
    component: () => import('@/pages/Internships.vue'),
  },
  {
    path: "/my-internships",
    name: "MyInternships",
    component: () => import('@/pages/MyInternships.vue'),
  },
  {
    path: "/my-internships/:name",
    name: "MyInternship",
    component: () => import('@/pages/MyInternship.vue'),
    props: true,
  },
  {
    path: "/internships/:name",
    name: "Internship",
    component: () => import('@/pages/Internship.vue'),
    props: true,
  },
  {
    path: "/partner",
    redirect: "/partner/profile",
  },
  {
    path: "/partner/profile",
    name: "PartnerProfile",
    component: () => import('@/pages/PartnerProfile.vue'),
  },
  {
    path: "/partner/people",
    name: "PartnerPeople",
    component: () => import('@/pages/PartnerPeople.vue'),
  },
  {
    path: "/partner/jobs",
    name: "PartnerJobPostings",
    component: () => import('@/pages/PartnerJobPostings.vue'),
  },
  {
    path: "/partner/jobs/new",
    name: "PartnerJobPostingNew",
    component: () => import('@/pages/PartnerJobPostingForm.vue'),
  },
  {
    path: "/partner/jobs/:name/edit",
    name: "PartnerJobPostingEdit",
    component: () => import('@/pages/PartnerJobPostingForm.vue'),
    props: true,
  },
  {
    path: "/partner/jobs/:name",
    name: "PartnerJobPosting",
    component: () => import('@/pages/PartnerJobPosting.vue'),
    props: true,
  },
  {
    path: "/partner/jobs/:name/applications/:appName",
    name: "PartnerApplication",
    component: () => import('@/pages/PartnerApplication.vue'),
    props: true,
  },
  {
    path: "/partner/internships",
    name: "PartnerInternshipPostings",
    component: () => import('@/pages/PartnerInternshipPostings.vue'),
  },
  {
    path: "/partner/internships/new",
    name: "PartnerInternshipPostingNew",
    component: () => import('@/pages/PartnerInternshipPostingForm.vue'),
  },
  {
    path: "/partner/internships/:name/edit",
    name: "PartnerInternshipPostingEdit",
    component: () => import('@/pages/PartnerInternshipPostingForm.vue'),
    props: true,
  },
  {
    path: "/partner/internships/:name",
    name: "PartnerInternshipPosting",
    component: () => import('@/pages/PartnerInternshipPosting.vue'),
    props: true,
  },
  {
    path: "/partner/internships/:name/applicants/:appName",
    name: "PartnerInternshipApplicant",
    component: () => import('@/pages/PartnerInternshipApplicant.vue'),
    props: true,
  },
  {
    path: "/partner/interns",
    name: "PartnerInterns",
    component: () => import('@/pages/PartnerInterns.vue'),
  },
  {
    path: "/grades",
    name: "Transcripts",
    component: () => import('@/pages/Grades.vue'),
  },
  {
    // The arc across every course (ADR 065). Without a student it is the
    // reader's own; with one it is a mentee's, which the server checks.
    path: "/development-plans/:student?",
    name: "SelfDevelopmentPlans",
    component: () => import('@/pages/SelfDevelopmentPlans.vue'),
    props: true,
  },
  {
    // A student's competency reviews, one course at a time (privatedocs p012
    // decision 3). Renders an empty state for everyone else, so the route
    // needs no role guard.
    path: "/my-formation",
    name: "MyFormation",
    component: () => import('@/pages/MyFormation.vue'),
  },
  {
    // Competency progress across sections (privatedocs p012 decision 5); the
    // server scopes it, so the route needs no role guard.
    path: "/cbe-overview",
    name: "CbeOverview",
    component: () => import('@/pages/CbeOverview.vue'),
  },
  {
    // The profile under Transcripts became My Formation (privatedocs p012).
    path: "/competency-profile",
    name: "CompetencyProfile",
    redirect: { name: "MyFormation" },
  },
  {
    path: "/courses",
    name: "Courses",
    component: () => import('@/pages/Courses.vue'),
  },
	{
		path: '/courses/:courseName',
		name: 'CourseDetail',
		component: () => import('@/pages/CourseDetail.vue'),
		props: true,
	},
  {
    path: '/courses/:courseName/status',
    name: 'CourseStatus',
    component: () => import('@/pages/CourseStatus.vue'),
    props: true,
  },
  {
    path: '/courses/:courseName/withdraw',
    name: 'CourseWithdrawalRequest',
    component: () => import('@/pages/CourseWithdrawalRequest.vue'),
    props: true,
  },
  {
    path: "/courses/:courseName/assessment",
    name: "CourseAssessment",
    component: () => import('@/pages/CourseAssessment.vue'),
    props: true,
  },
  {
    // Student-facing competency self-assessment (ADR 065). Without a competency
    // it lists them; with one it opens that competency's form.
    path: "/courses/:courseName/self-assessment/:competency?",
    name: "CompetencySelfAssessment",
    component: () => import('@/pages/CompetencySelfAssessment.vue'),
    props: true,
  },
  {
    // The student's own plan for what comes next (ADR 065). Renders an
    // explanatory empty state on an ordinary course, so no role guard.
    path: "/courses/:courseName/development-plan",
    name: "PersonalDevelopmentPlan",
    component: () => import('@/pages/PersonalDevelopmentPlan.vue'),
    props: true,
  },
  {
    // Optional Aretenic surface (ADR 030). Renders an explanatory empty state when the app is
    // absent or no report exists yet, so the route is harmless either way.
    path: "/courses/:courseName/outcome-report",
    name: "CourseOutcomeReport",
    component: () => import('@/pages/CourseOutcomeReport.vue'),
    props: true,
  },
  {
    // Optional Aretenic surface (ADR 030). No token appears on this path — end-of-course feedback
    // is portal-only, so the invitation resolves from the session (decisions/035 section 7).
    path: "/courses/:courseName/feedback",
    name: "CourseFeedback",
    component: () => import('@/pages/CourseFeedback.vue'),
    props: true,
  },
  {
		path: '/courses/:courseName/learn/:chapterNumber-:lessonNumber',
		name: 'Lesson',
		component: () => import('@/pages/Lesson.vue'),
		props: true,
	},
  {
		path: '/courses/:courseName/edit',
		name: 'CourseForm',
		component: () => import('@/pages/CourseForm.vue'),
		props: true,
	},
  {
		path: '/courses/:courseName/learn/:chapterNumber-:lessonNumber/edit',
		name: 'LessonForm',
		component: () => import('@/pages/LessonForm.vue'),
		props: true,
	},
  {
    path: "/instructorprofile/:instructorName",
    name: "InstructorProfile",
    component: () => import('@/pages/InstructorProfile.vue'),
    props: true,
  },
  {
		path: '/quizzes',
		name: 'Quizzes',
		component: () => import('@/pages/Quizzes.vue'),
	},
	{
		// Required: optional, it also matched /quizzes, so a reload of the list opened
		// an empty quiz form (102 §9).
		path: '/quizzes/:quizID',
		name: 'QuizForm',
		component: () => import('@/pages/QuizForm.vue'),
		props: true,
	},
	{
		path: '/quiz/:quizID',
		name: 'QuizPage',
		component: () => import('@/pages/QuizPage.vue'),
		props: true,
	},
	{
		path: '/quiz-submissions/:quizID',
		name: 'QuizSubmissionList',
		component: () => import('@/pages/QuizSubmissionList.vue'),
		props: true,
	},
	{
		path: '/gradebook/:courseName/:quizID',
		name: 'QuizSubmissionCS',
		component: () => import('@/pages/QuizSubmissionCS.vue'),
		props: true,
	},
	{
		path: '/quiz-submission/:submission',
		name: 'QuizSubmission',
		component: () => import('@/pages/QuizSubmission.vue'),
		props: true,
	},
	{
		path: '/assignments',
		name: 'Assignments',
		component: () => import('@/pages/Assignments.vue'),
	},
	{
		path: '/assignments/:assignmentID',
		name: 'AssignmentForm',
		component: () => import('@/pages/AssignmentForm.vue'),
		props: true,
	},
	{
		path: '/gradebook/:courseName/assignment-submissions/:assignmentID/:submissionName',
		name: 'AssignmentSubmission',
		component: () => import('@/pages/AssignmentSubmission.vue'),
		props: true,
	},
	{
		path:'/assignment-submissions',
		name: 'AssignmentSubmissionList',
		component: () => import('@/pages/AssignmentSubmissionList.vue'),
	},
	{
		path: '/gradebook/:courseName/assignment-submissions/:assignmentID',
		name: 'AssignmentSubmissionCS',
		component: () => import('@/pages/AssignmentSubmissionCS.vue'),
		props: true,
	},
	{
		path: '/exams',
		name: 'Exams',
		component: () => import('@/pages/Exams.vue'),
	},
	{
  		// Required, for the same reason as /quizzes/:quizID.
  		path: '/exams/:examID',
  		name: 'ExamForm',
  		component: () => import('@/pages/ExamForm.vue'),
  		props: true,
	},
	{
		path: '/exam/:examID',
		name: 'ExamPage',
		component: () => import('@/pages/ExamPage.vue'),
		props: true,
	},
	{
		path: '/exam-submissions/:examID',
		name: 'ExamSubmissionList',
		component: () => import('@/pages/ExamSubmissionList.vue'),
		props: true,
	},
	{
		path: '/gradebook/:courseName/exam-submissions/:examID/:submission',
		name: 'ExamSubmission',
		component: () => import('@/pages/ExamSubmission.vue'),
		props: true,
	},
	{
		path: '/gradebook/:courseName/exam-submissions/:examID',
		name: 'ExamSubmissionCS',
		component: () => import('@/pages/ExamSubmissionCS.vue'),
		props: true,
	},
	{
		path: '/gradebook/:courseName',
		name: 'Gradebook',
		component: () => import('@/pages/Gradebook.vue'),
		props: true,
	},
	{
		// Competency-based sections get their own grading surface rather than
		// extra columns in the numeric gradebook (ADR 065 section 9). The route
		// exists unconditionally and explains itself on an ordinary section.
		path: '/competency-gradebook/:courseName',
		name: 'CompetencyGradebook',
		component: () => import('@/pages/CompetencyGradebook.vue'),
		props: true,
	},
	{
		path: '/attendance/:courseName',
		name: 'StudentAttendanceCS',
		component: () => import('@/pages/StudentAttendanceCS.vue'),
		props: true,
	},
	{
		path: '/attendance-checkin',
		name: 'CourseCheckin',
		component: () => import('@/pages/CourseCheckin.vue'),
	},
		{
		path: '/discussion-activities',
		name: 'DiscussionActivities',
		component: () => import('@/pages/DiscussionActivities.vue'),
	},
	{
  		path: '/discussion-activities/:discussionID',
  		name: 'DiscussionActivityForm',
  		component: () => import('@/pages/DiscussionActivityForm.vue'),
  		props: true,
	},
		{
		path: '/gradebook/:courseName/discussion-submissions/:discussionID',
		name: 'DiscussionActivitySubmissionCS',
		component: () => import('@/pages/DiscussionActivitySubmissionCS.vue'),
		props: true,
	},
	{
		path: '/gradebook/:courseName/discussion-submissions/:discussionID/:submissionName',
		name: 'DiscussionActivitySubmission',
		component: () => import('@/pages/DiscussionActivitySubmission.vue'),
		props: true,
	},
	// Oral activities (decisions/100b).
	{
		path: '/oral-activities',
		name: 'OralActivities',
		component: () => import('@/pages/OralActivities.vue'),
	},
	{
		path: '/oral-activities/:activityID',
		name: 'OralActivityForm',
		component: () => import('@/pages/OralActivityForm.vue'),
		props: true,
	},
	{
		// Group meetings for an oral activity on one section (decisions/100d-a).
		path: '/courses/:courseName/oral-meetings/:activityID',
		name: 'OralActivityMeetingsConfigure',
		component: () => import('@/pages/OralActivityMeetingsConfigure.vue'),
		props: true,
	},
	{
		path: '/gradebook/:courseName/oral-submissions/:activityID',
		name: 'OralActivitySubmissionCS',
		component: () => import('@/pages/OralActivitySubmissionCS.vue'),
		props: true,
	},
	{
		path: '/gradebook/:courseName/oral-submissions/:activityID/:submissionName',
		name: 'OralActivitySubmission',
		component: () => import('@/pages/OralActivitySubmission.vue'),
		props: true,
	},
	// Feedback from others (decisions/128).
	{
		path: '/feedback-activities',
		name: 'FeedbackActivities',
		component: () => import('@/pages/FeedbackActivities.vue'),
	},
	{
		path: '/feedback-activities/:activityID',
		name: 'FeedbackActivityForm',
		component: () => import('@/pages/FeedbackActivityForm.vue'),
		props: true,
	},
	{
		path: '/gradebook/:courseName/feedback-submissions/:activityID',
		name: 'FeedbackActivitySubmissionCS',
		component: () => import('@/pages/FeedbackActivitySubmissionCS.vue'),
		props: true,
	},
	{
		path: '/gradebook/:courseName/feedback-submissions/:activityID/:submissionName',
		name: 'FeedbackActivitySubmission',
		component: () => import('@/pages/FeedbackActivitySubmission.vue'),
		props: true,
	},
	{
		path: '/discussion-activity-submissions',
		name: 'DiscussionActivitySubmissionList',
		component: () => import('@/pages/DiscussionActivitySubmissionList.vue'),

	},

	
	{
		path: '/mock',
		name: 'Mock',
		component: () => import('@/pages/Mock.vue'),
	},
	// Group work, topics, peer review and teammate ratings (decisions/120).
	{
		path: '/courses/:courseName/peer-review/:review',
		name: 'PeerReview',
		component: () => import('@/pages/PeerReview.vue'),
		props: true,
	},
	{
		path: '/courses/:courseName/group-work/:activityDoctype/:activity',
		name: 'ActivityGroupWork',
		component: () => import('@/pages/ActivityGroupWork.vue'),
		props: true,
	},
	{
		path: '/courses/:courseName/student-group',
		name: 'StudentGroup',
		component: () => import('@/pages/StudentGroup.vue'),
		props: true,
	},
	{
		path: '/courses/:courseName/course-calendar',
		name: 'CourseCalendar',
		component: () => import('@/pages/CourseCalendar.vue'),
		props: true,
	},
  {
    // decisions/127 §7: the session student's meetings and due dates.
    path: "/schedule",
    name: "MySchedule",
    component: () => import('@/pages/MySchedule.vue'),
  },
  {
    path: "/program-audit",
    name: "ProgramAudit",
    component: () => import('@/pages/ProgramAudit.vue'),
  },
  {
    path: "/culminating-project",
    name: "CulminatingProject",
    component: () => import('@/pages/CulminatingProject.vue'),
  },
  {
    path: "/faculty-worklist",
    name: "FacultyWorklist",
    component: () => import('@/pages/FacultyWorklist.vue'),
  },
  {
    path: "/lesson-library",
    name: "LessonLibrary",
    component: () => import('@/pages/LessonLibrary.vue'),
  },
  {
    path: "/lesson-library/:name",
    name: "LibraryLessonForm",
    component: () => import('@/pages/LibraryLessonForm.vue'),
    props: true,
  },
  {
    path: "/enrollment",
    name: "Enrollment",
    component: () => import('@/pages/Enrollment.vue'),
  },
  {
    path: "/announcements",
    redirect: "/inbox",
  },
  {
    path: "/inbox",
    name: "Inbox",
    component: () => import('@/pages/Inbox.vue'),
  },
  {
    path: "/community",
    name: "Community",
    component: () => import('@/pages/Community.vue'),
  },
  {
    path: "/reading-plans",
    name: "ReadingPlans",
    component: () => import('@/pages/ReadingPlans.vue'),
  },
  {
    path: "/requirements",
    name: "Requirements",
    component: () => import('@/pages/Requirements.vue'),
  },
  {
    // privatedocs p030 §5: the server scopes every list to the caller's Student.
    path: "/my-records",
    name: "MyRecords",
    component: () => import('@/pages/MyRecords.vue'),
  },
  {
    path: "/preferences",
    name: "CommunicationPreferences",
    component: () => import('@/pages/CommunicationPreferences.vue'),
  },
  {
    path: "/alumni",
    name: "AlumniHome",
    component: () => import('@/pages/AlumniHome.vue'),
  },
  {
    path: "/alumni/directory",
    name: "AlumniDirectory",
    component: () => import('@/pages/AlumniDirectory.vue'),
  },
  {
    path: "/alumni/organizations",
    name: "PartnerOrganizationList",
    component: () => import('@/pages/PartnerOrganizationList.vue'),
  },
  {
    path: "/alumni/organizations/:name",
    name: "PartnerOrganizationDetail",
    component: () => import('@/pages/PartnerOrganization.vue'),
    props: true,
  },
  {
    path: "/alumni/profile",
    name: "AlumniProfile",
    component: () => import('@/pages/AlumniProfile.vue'),
  },
  {
    path: '/recommender-form/:name',
    name: 'RecommenderForm',
    component: () => import('@/pages/RecommenderForm.vue'),
    meta: { guest: true },
    props: true,
  },
  {
    // p031: reached from an email link; the signed token stands in for a login.
    path: '/preference-link',
    name: 'PreferenceLink',
    component: () => import('@/pages/PreferenceLink.vue'),
    meta: { guest: true },
  },
  {
    path :'/:catchAll(.*)',
    redirect: '/courses',
  }
]

const router = createRouter({
  history: createWebHistory('/seminary/'),
  routes,
})

router.beforeEach(async (to, from, next) => {
	const { userResource } = usersStore()
	let { isLoggedIn } = sessionStore()


	try {
		if (isLoggedIn) {
			await userResource.promise
		}
	} catch (error) {
		isLoggedIn = false
	}

  if (to.meta?.guest) {
    return next()
  }

  if (!isLoggedIn) {
    window.location.href = '/login'
    return
  }

  // ADR 074 — UX guard, not a security boundary: portal._require_org already
  // refuses server-side, and that stays the enforcement. Without this an
  // instructor with no Partner Contact could open New Job Posting, fill the
  // whole form, and only be told on submit that their account isn't linked to a
  // partner organization. Scoped narrowly to /partner/* on a flag get_user_info
  // already returns; routes whose empty state is honest are left alone.
  if (to.path.startsWith('/partner')) {
    const u = userResource?.data || {}
    if (!u.partner_org) return next('/courses')
  }

  // The portal's default path is /courses, which is empty for users who aren't
  // students/instructors (e.g. an external examiner). Send such non-members to
  // their own first stop instead of an odd blank Courses page.
  if (to.path === '/courses') {
    const u = userResource?.data || {}
    const isMember = u.is_student || u.is_instructor || u.is_moderator || u.is_system_manager
    if (!isMember) {
      if (u.has_culminating_projects) return next('/culminating-project')
      if (u.is_alumni) return next('/alumni')
      return next('/preferences')
    }
  }
  return next()
})


export default router