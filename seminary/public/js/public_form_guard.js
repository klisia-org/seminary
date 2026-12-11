// Spam checks on a public form (privatedocs p038). Framework-free, so a Jinja page, a Vue portal
// and an embedded widget all use the same file.
//
// On a page: put `<div data-public-form="<form name>"></div>` inside the <form>. It is filled with
// a hidden honeypot field, the hidden fields the server signs, and a captcha when the site has
// one. They are real inputs, so `new FormData(form)` carries them. In code:
//
//   const guard = await window.seminaryPublicForm.mount(element, "contact");
//   call(method, {...args, ...guard.values()});   // and guard.reset() after a failed send
//
// What to render comes from `seminary.public_forms.get_guard`; with no app registering checks it
// is empty and nothing is added.
(function () {
	if (window.seminaryPublicForm) return;

	const scripts = {};

	function loadScript(src) {
		if (!scripts[src]) {
			scripts[src] = new Promise((resolve, reject) => {
				const tag = document.createElement("script");
				tag.src = src;
				tag.async = true;
				tag.onload = resolve;
				tag.onerror = () => reject(new Error("Could not load " + src));
				document.head.appendChild(tag);
			});
		}
		return scripts[src];
	}

	async function fetchGuard(form) {
		const url = "/api/method/seminary.public_forms.get_guard?form=" + encodeURIComponent(form);
		const res = await fetch(url, { headers: { Accept: "application/json" } });
		if (!res.ok) return {};
		const data = await res.json();
		return data.message || {};
	}

	function hidden(name, value) {
		const input = document.createElement("input");
		input.type = "hidden";
		input.name = name;
		input.value = value;
		return input;
	}

	function honeypot(name) {
		// Off-screen rather than display:none, which some bots skip. People using a screen reader
		// never reach it: the wrapper is aria-hidden and the field is out of the tab order.
		const wrap = document.createElement("div");
		wrap.setAttribute("aria-hidden", "true");
		wrap.style.cssText =
			"position:absolute;left:-10000px;top:auto;width:1px;height:1px;overflow:hidden;";
		const input = document.createElement("input");
		input.type = "text";
		input.name = name;
		input.tabIndex = -1;
		input.autocomplete = "off";
		// Autofill still fills it at times; these ask password managers to leave it alone.
		for (const flag of ["data-1p-ignore", "data-lpignore", "data-bwignore"]) {
			input.setAttribute(flag, "true");
		}
		input.setAttribute("data-form-type", "other");
		wrap.appendChild(input);
		return { wrap, input };
	}

	async function mount(el, form) {
		if (el._publicForm) return el._publicForm;
		const state = { inputs: [], widget: null, api: null, token: "" };
		const handle = {
			values() {
				const out = {};
				for (const input of state.inputs) out[input.name] = input.value;
				return out;
			},
			reset() {
				if (state.api && state.widget !== null) window[state.api].reset(state.widget);
			},
		};
		el._publicForm = handle;
		const guard = await fetchGuard(form).catch(() => ({}));
		if (guard.honeypot) {
			const trap = honeypot(guard.honeypot);
			el.appendChild(trap.wrap);
			state.inputs.push(trap.input);
		}
		for (const [name, value] of Object.entries(guard.fields || {})) {
			const input = hidden(name, value);
			el.appendChild(input);
			state.inputs.push(input);
		}
		const captcha = guard.captcha;
		if (captcha && captcha.site_key && captcha.script && captcha.api) {
			const answer = hidden(captcha.field, "");
			el.appendChild(answer);
			state.inputs.push(answer);
			const box = document.createElement("div");
			box.className = "public-form-captcha";
			box.style.margin = "0.75rem 0";
			el.appendChild(box);
			try {
				await loadScript(captcha.script);
				state.api = captcha.api;
				state.widget = window[captcha.api].render(box, {
					sitekey: captcha.site_key,
					"response-field": false,
					callback: (token) => (answer.value = token),
					"expired-callback": () => (answer.value = ""),
					"error-callback": () => (answer.value = ""),
				});
			} catch (e) {
				// The server still asks for an answer, and says so when it gets none.
				console.warn("[public form]", e);
			}
		}
		return handle;
	}

	function mountAll(root) {
		for (const el of (root || document).querySelectorAll("[data-public-form]")) {
			mount(el, el.dataset.publicForm);
		}
	}

	window.seminaryPublicForm = { mount, mountAll };
	if (document.readyState === "loading") {
		document.addEventListener("DOMContentLoaded", () => mountAll());
	} else {
		mountAll();
	}
})();
