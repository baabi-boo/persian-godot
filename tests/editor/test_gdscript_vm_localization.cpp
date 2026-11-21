/**************************************************************************/
/*  test_gdscript_vm_localization.cpp                                      */
/**************************************************************************/
/*                         This file is part of:                          */
/*                             GODOT ENGINE                               */
/*                        https://godotengine.org                         */
/**************************************************************************/
/* Copyright (c) 2014-present Godot Engine contributors (see AUTHORS.md). */
/* Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur.                  */
/*                                                                        */
/* Permission is hereby granted, free of charge, to any person obtaining  */
/* a copy of this software and associated documentation files (the        */
/* "Software"), to deal in the Software without restriction, including    */
/* without limitation the rights to use, copy, modify, merge, publish,    */
/* distribute, sublicense, and/or sell copies of the Software, and to     */
/* permit persons to whom the Software is furnished to do so, subject to  */
/* the following conditions:                                              */
/*                                                                        */
/* The above copyright notice and this permission notice shall be         */
/* included in all copies or substantial portions of the Software.        */
/*                                                                        */
/* THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,        */
/* EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF     */
/* MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. */
/* IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY   */
/* CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,   */
/* TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE      */
/* SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.                 */
/**************************************************************************/

#include "tests/test_macros.h"

TEST_FORCE_LINK(test_gdscript_vm_localization)

#include "modules/modules_enabled.gen.h"

#if defined(MODULE_GDSCRIPT_ENABLED) && defined(TOOLS_ENABLED) && defined(DEBUG_ENABLED)

#include "core/config/engine.h"
#include "core/error/error_macros.h"
#include "core/string/translation.h"
#include "core/string/translation_server.h"

#include "modules/gdscript/gdscript.h"
#include "modules/gdscript/gdscript_function.h"

namespace TestGDScriptVMLocalization {

struct DiagnosticFixture {
	Ref<TranslationDomain> domain = TranslationServer::get_singleton()->get_editor_domain();
	HashSet<Ref<Translation>> original_translations = domain->get_translations();
	String original_locale = domain->get_locale_override();
	bool original_enabled = domain->is_enabled();
	bool original_pseudolocalization = domain->is_pseudolocalization_enabled();
	bool original_editor_hint = Engine::get_singleton()->is_editor_hint();
	bool original_print_error = CoreGlobals::print_error_enabled;
	ErrorHandlerList handler;
	Vector<String> errors;
	Vector<int> lines;

	static void capture(void *p_self, const char *p_func, const char *p_file, int p_line, const char *p_error, const char *p_errorexp, bool p_editor_notify, ErrorHandlerType p_type) {
		if (p_type != ERR_HANDLER_SCRIPT) {
			return;
		}
		DiagnosticFixture *self = static_cast<DiagnosticFixture *>(p_self);
		self->errors.push_back(String::utf8(p_error));
		self->lines.push_back(p_line);
	}

	DiagnosticFixture() {
		domain->clear();
		domain->set_locale_override("fa");
		domain->set_enabled(true);
		domain->set_pseudolocalization_enabled(false);
		Ref<Translation> translation;
		translation.instantiate();
		translation->set_locale("fa");
		translation->add_message("Invalid operands '%s' and '%s' in operator '%s'.", String(U"عملوندهای «%s» و «%s» در عملگر «%s» نامعتبرند."));
		translation->add_message("Assertion failed: %s", String(U"شرط تأییدی برقرار نیست: %s"));
		translation->add_message("Parse Error: %s", String(U"خطای تجزیه: %s"));
		translation->add_message("Expected variable name after \"var\".", String(U"پس از «var» نام متغیر لازم است."));
		// Code type names and complete user messages must never become lookup keys.
		translation->add_message("int", String(U"عددصحیح‌کد"));
		translation->add_message("String", String(U"رشته‌کد"));
		translation->add_message("User Node %s res://Player.gd", String(U"متن کاربر نباید عوض شود"));
		domain->add_translation(translation);
		Engine::get_singleton()->set_editor_hint(false);
		CoreGlobals::print_error_enabled = false;
		handler.errfunc = capture;
		handler.userdata = this;
		add_error_handler(&handler);
		// Unit-test startup registers the language but does not populate its
		// native-class globals. Match the upstream dynamic-script test setup.
		GDScriptLanguage::get_singleton()->init();
	}

	~DiagnosticFixture() {
		remove_error_handler(&handler);
		CoreGlobals::print_error_enabled = original_print_error;
		Engine::get_singleton()->set_editor_hint(original_editor_hint);
		domain->clear();
		for (const Ref<Translation> &translation : original_translations) {
			domain->add_translation(translation);
		}
		domain->set_locale_override(original_locale);
		domain->set_enabled(original_enabled);
		domain->set_pseudolocalization_enabled(original_pseudolocalization);
	}

	String describe() const {
		String result;
		for (int i = 0; i < errors.size(); i++) {
			result += vformat("line %d: %s\n", lines[i], errors[i]);
		}
		return result;
	}

	void clear() {
		errors.clear();
		lines.clear();
	}
};

TEST_CASE("[GDScriptLocalization] VM errors localize only for editor execution") {
	DiagnosticFixture fixture;
	Ref<GDScript> script;
	script.instantiate();
	script->set_source_code("@tool\nextends RefCounted\nstatic func probe(left: Variant, right: Variant) -> Variant:\n\treturn left + right\n");
	const Error reload_error = script->reload();
	INFO("GDScript reload diagnostics: ", fixture.describe());
	REQUIRE(reload_error == OK);
	if (reload_error != OK) {
		return; // REQUIRE does not stop execution in no-exception builds.
	}
	const HashMap<StringName, GDScriptFunction *>::ConstIterator function = script->get_member_functions().find("probe");
	REQUIRE(static_cast<bool>(function));
	if (!function) {
		return;
	}
	Variant left = 7;
	Variant right = "value";
	const Variant *arguments[] = { &left, &right };
	const bool modes[] = { false, true, false };
	for (bool editor : modes) {
		Engine::get_singleton()->set_editor_hint(editor);
		fixture.clear();
		Callable::CallError error;
		function->value->call(nullptr, arguments, 2, error);
		INFO("Editor execution: ", editor, "; VM diagnostics: ", fixture.describe());
		REQUIRE(fixture.errors.size() == 1);
		if (fixture.errors.size() != 1) {
			return;
		}
		CHECK(fixture.errors[0] == (editor ? String(U"عملوندهای «int» و «String» در عملگر «+» نامعتبرند.") : String("Invalid operands 'int' and 'String' in operator '+'.")));
		CHECK(fixture.lines[0] == 4);
	}
}

TEST_CASE("[GDScriptLocalization] VM assertion localization preserves user messages") {
	DiagnosticFixture fixture;
	Ref<GDScript> script;
	script.instantiate();
	script->set_source_code("@tool\nextends RefCounted\nstatic func probe(message: String) -> void:\n\tassert(false, message)\n");
	const Error reload_error = script->reload();
	INFO("GDScript reload diagnostics: ", fixture.describe());
	REQUIRE(reload_error == OK);
	if (reload_error != OK) {
		return; // REQUIRE does not stop execution in no-exception builds.
	}
	const HashMap<StringName, GDScriptFunction *>::ConstIterator function = script->get_member_functions().find("probe");
	REQUIRE(static_cast<bool>(function));
	if (!function) {
		return;
	}
	Variant message = "User Node %s res://Player.gd";
	const Variant *arguments[] = { &message };
	const bool modes[] = { false, true };
	for (bool editor : modes) {
		Engine::get_singleton()->set_editor_hint(editor);
		fixture.clear();
		Callable::CallError error;
		function->value->call(nullptr, arguments, 1, error);
		INFO("Editor execution: ", editor, "; VM diagnostics: ", fixture.describe());
		REQUIRE(fixture.errors.size() == 1);
		if (fixture.errors.size() != 1) {
			return;
		}
		CHECK(fixture.errors[0] == (editor ? String(U"شرط تأییدی برقرار نیست: User Node %s res://Player.gd") : String("Assertion failed: User Node %s res://Player.gd")));
		CHECK(message == Variant("User Node %s res://Player.gd"));
		CHECK(fixture.lines[0] == 4);
	}
}

TEST_CASE("[GDScriptLocalization] Resource reload localizes diagnostic prefix and parser text") {
	DiagnosticFixture fixture;
	const bool modes[] = { false, true };
	for (bool editor : modes) {
		Engine::get_singleton()->set_editor_hint(editor);
		Ref<GDScript> script;
		script.instantiate();
		script->set_source_code("extends RefCounted\nvar = 1\n");
		fixture.clear();
		const Error reload_error = script->reload();
		INFO("Editor execution: ", editor, "; parser diagnostics: ", fixture.describe());
		REQUIRE(reload_error == ERR_PARSE_ERROR);
		if (reload_error != ERR_PARSE_ERROR) {
			return;
		}
		REQUIRE_FALSE(fixture.errors.is_empty());
		if (fixture.errors.is_empty()) {
			return;
		}
		CHECK(fixture.errors[0] == (editor ? String(U"خطای تجزیه: پس از «var» نام متغیر لازم است.") : String("Parse Error: Expected variable name after \"var\".")));
		CHECK(fixture.lines[0] == 2);
	}
}

} // namespace TestGDScriptVMLocalization

#endif // MODULE_GDSCRIPT_ENABLED && TOOLS_ENABLED && DEBUG_ENABLED
