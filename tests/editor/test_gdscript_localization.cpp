/**************************************************************************/
/*  test_gdscript_localization.cpp                                         */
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

TEST_FORCE_LINK(test_gdscript_localization)

#include "modules/modules_enabled.gen.h"

#if defined(MODULE_GDSCRIPT_ENABLED) && defined(TOOLS_ENABLED) && defined(DEBUG_ENABLED)

#include "core/config/engine.h"
#include "core/config/project_settings.h"
#include "core/io/dir_access.h"
#include "core/io/file_access.h"
#include "core/string/translation.h"
#include "core/string/translation_server.h"
#include "tests/test_utils.h"

#include "modules/gdscript/editor/gdscript_editor_language.h"
#include "modules/gdscript/gdscript_analyzer.h"
#include "modules/gdscript/gdscript_cache.h"
#include "modules/gdscript/gdscript_compiler.h"
#include "modules/gdscript/gdscript_linter.h"
#include "modules/gdscript/gdscript_parser.h"
#include "modules/gdscript/gdscript_tokenizer.h"
#include "modules/gdscript/gdscript_warning.h"

namespace TestGDScriptLocalization {

// Test the diagnostic plumbing independently of evolving translation wording.
// The package smoke test separately compares every compiled catalog entry.
struct TranslationFixture {
	Ref<TranslationDomain> domain = TranslationServer::get_singleton()->get_editor_domain();
	HashSet<Ref<Translation>> original_translations = domain->get_translations();
	String original_locale = domain->get_locale_override();
	bool original_enabled = domain->is_enabled();
	bool original_pseudolocalization = domain->is_pseudolocalization_enabled();

	TranslationFixture() {
		domain->clear();
		domain->set_locale_override("fa");
		domain->set_enabled(true);
		domain->set_pseudolocalization_enabled(false);
		Ref<Translation> translation;
		translation.instantiate();
		translation->set_locale("fa");
		translation->add_message("Expected variable name after \"var\".", String(U"پس از «var» نام متغیر لازم است."));
		translation->add_message("Cannot %s a value of type \"%s\" as \"%s\".", String(U"%s مقداری از نوع «%s» به‌عنوان «%s» ممکن نیست."));
		translation->add_message("return", String(U"بازگرداندن"));
		translation->add_message("Cannot use a decimal point twice in a number.", String(U"در یک عدد نمی‌توان دو ممیز به کار برد."));
		translation->add_message("The local %s \"%s\" is shadowing an already-declared %s at line %s in the current class.", String(U"%s محلی «%s» یک %s از پیش تعریف‌شده در خط %s کلاس را می‌پوشاند."));
		translation->add_message("The %s \"%s\" has the same name as a %s.", String(U"%s «%s» هم‌نام یک %s است."));
		translation->add_message("global class defined in \"%s\"", String(U"کلاس سراسری تعریف‌شده در «%s»"));
		translation->add_message("The local variable \"%s\" is declared but never used in the block. If this is intended, prefix it with an underscore: \"_%s\".", String(U"متغیر محلی «%s» استفاده نشده است. اگر عمدی است، نام «_%s» را به کار ببرید."));
		translation->add_message("Empty script file.", String(U"فایل اسکریپت خالی است."));
		translation->add_message(" (Warning treated as error.)", String(U" (هشدار به‌عنوان خطا در نظر گرفته شد.)"));
		translation->add_message("Division by zero error", String(U"خطای تقسیم بر صفر"));
		translation->add_message("Modulo by zero error", String(U"خطای باقیماندهٔ تقسیم بر صفر"));
		translation->add_message("Invalid operands for bit shifting. Only positive operands are supported.", String(U"عملوندهای جابه‌جایی بیتی نامعتبرند. تنها عملوندهای مثبت پشتیبانی می‌شوند."));
		translation->add_message("Invalid base object for 'in'", String(U"شیء پایه برای «in» نامعتبر است"));
		translation->add_message("not enough arguments for format string", String(U"تعداد آرگومان‌ها برای رشتهٔ قالب کافی نیست"));
		translation->add_message("a number is required", String(U"یک عدد لازم است"));
		translation->add_message("%v requires a vector type (Vector2/3/4/2i/3i/4i)", String(U"%v به یک نوع برداری نیاز دارد (Vector2/3/4/2i/3i/4i)"));
		translation->add_message("unsigned integer is lower than minimum", String(U"عدد صحیح بدون علامت از کمینه کمتر است"));
		translation->add_message("unsigned integer is invalid Unicode character", String(U"عدد صحیح بدون علامت، نویسهٔ معتبر یونیکد نیست"));
		translation->add_message("unsigned integer is greater than maximum", String(U"عدد صحیح بدون علامت از بیشینه بیشتر است"));
		translation->add_message("%c requires number or single-character string", String(U"%c به عدد یا رشته‌ای تک‌نویسه‌ای نیاز دارد"));
		translation->add_message("too many decimal points in format", String(U"تعداد ممیزهای اعشاری در قالب بیش از حد است"));
		translation->add_message("* wants number or vector", String(U"* به عدد یا بردار نیاز دارد"));
		translation->add_message("unsupported format character", String(U"نویسهٔ قالب پشتیبانی نمی‌شود"));
		translation->add_message("incomplete format", String(U"قالب ناقص است"));
		translation->add_message("not all arguments converted during string formatting", String(U"همهٔ آرگومان‌ها هنگام قالب‌بندی رشته تبدیل نشدند"));
		translation->add_message("Invalid type argument for convert(), use TYPE_* constants.", String(U"آرگومان نوع برای convert() نامعتبر است؛ از ثابت‌های TYPE_* استفاده کنید."));
		translation->add_message("Expected a string of length 1 (a character).", String(U"یک رشته به طول ۱ (یک نویسه) انتظار می‌رفت."));
		translation->add_message("Invalid type argument for is_instance_of(), use TYPE_* constants for built-in types.", String(U"آرگومان نوع برای is_instance_of() نامعتبر است؛ برای نوع‌های داخلی از ثابت‌های TYPE_* استفاده کنید."));
		translation->add_message("Type argument is a previously freed instance.", String(U"آرگومان نوع، نمونه‌ای است که پیش‌تر آزاد شده است."));
		translation->add_message("Invalid type argument for is_instance_of(), should be a TYPE_* constant, a class, or a script.", String(U"آرگومان نوع برای is_instance_of() نامعتبر است؛ باید یک ثابت TYPE_*، یک کلاس یا یک اسکریپت باشد."));
		translation->add_message("Value argument is a previously freed instance.", String(U"آرگومان مقدار، نمونه‌ای است که پیش‌تر آزاد شده است."));
		translation->add_message("%d is not a valid character code.", String(U"%d کد نویسهٔ معتبری نیست."));
		translation->add_message("Value of type '%s' can't provide a length.", String(U"مقداری از نوع «%s» طول ندارد."));
		translation->add_message("variable", String(U"متغیر"));
		translation->add_message("constant", String(U"ثابت"));
		translation->add_message("Identifier", String(U"شناسه"));
		translation->add_message("identifier \"%s\"", String(U"شناسهٔ «%s»"));
		translation->add_message("The class \"%s\" shadows a native class", String(U"کلاس «%s» یک کلاس بومی هم‌نام را می‌پوشاند"));
		translation->add_message("Node", String(U"گره‌کد"));
		// These deliberately collide with source tokens: they must not affect code.
		translation->add_message("var", String(U"متغیرکد"));
		translation->add_message("if", String(U"اگرکد"));
		translation->add_message(":", String(U"دونقطه"));
		domain->add_translation(translation);
	}

	~TranslationFixture() {
		domain->clear();
		for (const Ref<Translation> &translation : original_translations) {
			domain->add_translation(translation);
		}
		domain->set_locale_override(original_locale);
		domain->set_enabled(original_enabled);
		domain->set_pseudolocalization_enabled(original_pseudolocalization);
	}
};

struct WarningSettingsScope {
	ProjectSettings *settings = ProjectSettings::get_singleton();
	HashMap<StringName, Variant> original;

	WarningSettingsScope(GDScriptWarning::Code p_code, GDScriptWarning::WarnLevel p_level) {
		for (const String &name : { String("debug/gdscript/warnings/enable"), String("debug/gdscript/warnings/directory_rules"), GDScriptWarning::get_setting_path_from_code(p_code) }) {
			original.insert(name, settings->get_setting(name));
		}
		settings->set_setting("debug/gdscript/warnings/enable", true);
		settings->set_setting("debug/gdscript/warnings/directory_rules", Dictionary());
		settings->set_setting(GDScriptWarning::get_setting_path_from_code(p_code), (int)p_level);
		GDScriptParser::update_project_settings();
	}

	~WarningSettingsScope() {
		for (const KeyValue<StringName, Variant> &entry : original) {
			settings->set_setting(entry.key, entry.value);
		}
		GDScriptParser::update_project_settings();
	}
};

static void check_same_location(const GDScriptParser::ParserError &p_source, const GDScriptParser::ParserError &p_localized) {
	CHECK(p_source.start_line == p_localized.start_line);
	CHECK(p_source.start_column == p_localized.start_column);
	CHECK(p_source.end_line == p_localized.end_line);
	CHECK(p_source.end_column == p_localized.end_column);
}

static GDScriptTokenizer::Token first_tokenizer_error(GDScriptTokenizerText &p_tokenizer) {
	// A finite bound also makes a scanner-regression failure terminate promptly.
	for (int i = 0; i < 64; i++) {
		GDScriptTokenizer::Token token = p_tokenizer.scan();
		if (token.type == GDScriptTokenizer::Token::ERROR || token.type == GDScriptTokenizer::Token::TK_EOF) {
			return token;
		}
	}
	return GDScriptTokenizer::Token();
}

TEST_CASE("[GDScriptLocalization] Parser localization is opt-in and preserves locations") {
	TranslationFixture fixture;
	GDScriptParser source;
	GDScriptParser localized;
	REQUIRE(source.parse("var = 1\n", "res://persian_diagnostics.gd", false) == ERR_PARSE_ERROR);
	REQUIRE(localized.parse("var = 1\n", "res://persian_diagnostics.gd", false, true, true) == ERR_PARSE_ERROR);
	REQUIRE_FALSE(source.get_errors().is_empty());
	REQUIRE_FALSE(localized.get_errors().is_empty());
	CHECK(source.get_errors().front()->get().message == "Expected variable name after \"var\".");
	CHECK(localized.get_errors().front()->get().message == String(U"پس از «var» نام متغیر لازم است."));
	check_same_location(source.get_errors().front()->get(), localized.get_errors().front()->get());
}

TEST_CASE("[GDScriptLocalization] Reused parser restores default diagnostic behavior") {
	TranslationFixture fixture;
	GDScriptParser parser;
	CHECK(parser.parse("var = 1\n", "res://persian_diagnostics.gd", false, true, true) == ERR_PARSE_ERROR);
	CHECK(parser.is_localizing_errors());
	CHECK(parser.parse("var = 1\n", "res://persian_diagnostics.gd", false) == ERR_PARSE_ERROR);
	CHECK_FALSE(parser.is_localizing_errors());
	REQUIRE_FALSE(parser.get_errors().is_empty());
	CHECK(parser.get_errors().front()->get().message == "Expected variable name after \"var\".");
}

TEST_CASE("[GDScriptLocalization] Analyzer formats translated templates with original type names") {
	TranslationFixture fixture;
	const String script = "func test() -> int:\n\treturn \"value\"\n";
	GDScriptParser source;
	GDScriptParser localized;
	REQUIRE(source.parse(script, "res://persian_analyzer.gd", false) == OK);
	REQUIRE(localized.parse(script, "res://persian_analyzer.gd", false, true, true) == OK);
	GDScriptAnalyzer source_analyzer(&source);
	GDScriptAnalyzer localized_analyzer(&localized);
	REQUIRE(source_analyzer.analyze() == ERR_PARSE_ERROR);
	REQUIRE(localized_analyzer.analyze() == ERR_PARSE_ERROR);
	REQUIRE_FALSE(source.get_errors().is_empty());
	REQUIRE_FALSE(localized.get_errors().is_empty());
	CHECK(source.get_errors().front()->get().message == "Cannot return a value of type \"String\" as \"int\".");
	CHECK(localized.get_errors().front()->get().message == String(U"بازگرداندن مقداری از نوع «String» به‌عنوان «int» ممکن نیست."));
	check_same_location(source.get_errors().front()->get(), localized.get_errors().front()->get());
}

TEST_CASE("[GDScriptLocalization] Compiler preserves class names and runtime diagnostics") {
	TranslationFixture fixture;
	struct EditorHintScope {
		bool original = Engine::get_singleton()->is_editor_hint();
		~EditorHintScope() { Engine::get_singleton()->set_editor_hint(original); }
	} editor_hint;

	struct Mode {
		bool editor;
		bool localized_parser;
	};
	const Mode modes[] = { { false, false }, { false, true }, { true, false } };
	for (const Mode &mode : modes) {
		Engine::get_singleton()->set_editor_hint(mode.editor);
		GDScriptParser parser;
		REQUIRE(parser.parse("class_name CompilerLocalizationProbe\nextends RefCounted\n", "res://compiler_localization.gd", false, true, mode.localized_parser) == OK);
		GDScriptAnalyzer analyzer(&parser);
		REQUIRE(analyzer.analyze() == OK);

		// Simulate a native-class collision arising after analysis so that this
		// exercises the compiler's diagnostic, rather than the analyzer's check.
		GDScriptParser::ClassNode *root = parser.get_tree();
		REQUIRE(root->identifier != nullptr);
		root->identifier->name = "Node";
		Ref<GDScript> script;
		script.instantiate();
		GDScriptCompiler compiler;
		REQUIRE(compiler.compile(&parser, script.ptr()) == ERR_ALREADY_EXISTS);
		const String expected = mode.editor || mode.localized_parser
				? String(U"کلاس «Node» یک کلاس بومی هم‌نام را می‌پوشاند")
				: String("The class \"Node\" shadows a native class");
		CHECK(compiler.get_error() == expected);
		CHECK(compiler.get_error_line() == root->start_line);
		CHECK(compiler.get_error_column() == root->start_column);
		CHECK(root->identifier->name == "Node");
		CHECK(parser.is_localizing_errors() == mode.localized_parser);
	}
}

TEST_CASE("[GDScriptLocalization] Tokenizer diagnostics preserve lexical error positions") {
	TranslationFixture fixture;
	GDScriptTokenizerText source;
	GDScriptTokenizerText localized;
	source.set_source_code("var variable = 1.2.3\n");
	localized.set_localize_errors(true);
	localized.set_source_code("var variable = 1.2.3\n");
	const GDScriptTokenizer::Token source_error = first_tokenizer_error(source);
	const GDScriptTokenizer::Token localized_error = first_tokenizer_error(localized);
	REQUIRE(source_error.type == GDScriptTokenizer::Token::ERROR);
	REQUIRE(localized_error.type == GDScriptTokenizer::Token::ERROR);
	CHECK(String(source_error.literal) == "Cannot use a decimal point twice in a number.");
	CHECK(String(localized_error.literal) == String(U"در یک عدد نمی‌توان دو ممیز به کار برد."));
	CHECK(source_error.start_line == localized_error.start_line);
	CHECK(source_error.start_column == localized_error.start_column);
	CHECK(source_error.end_line == localized_error.end_line);
	CHECK(source_error.end_column == localized_error.end_column);
}

TEST_CASE("[GDScriptLocalization] Constant-folding error details localize without changing values") {
	TranslationFixture fixture;
	struct ErrorExample {
		const char *source;
		const char *detail;
		const char32_t *translated_detail;
	};
	const ErrorExample examples[] = {
		{ "const BAD = 1 / 0\n", "Division by zero error", U"خطای تقسیم بر صفر" },
		{ "const BAD = 1 % 0\n", "Modulo by zero error", U"خطای باقیماندهٔ تقسیم بر صفر" },
		{ "const BAD = \"%d\" % \"abc\"\n", "a number is required", U"یک عدد لازم است" },
		{ "const BAD = char(-1)\n", "-1 is not a valid character code.", U"-1 کد نویسهٔ معتبری نیست." },
		{ "const BAD = len(123)\n", "Value of type 'int' can't provide a length.", U"مقداری از نوع «int» طول ندارد." },
		{ "const BAD = ord(\"ab\")\n", "Expected a string of length 1 (a character).", U"یک رشته به طول ۱ (یک نویسه) انتظار می‌رفت." },
	};
	for (const ErrorExample &example : examples) {
		CAPTURE(example.source);
		GDScriptParser original;
		GDScriptParser localized;
		REQUIRE(original.parse(example.source, "res://persian_constant.gd", false) == OK);
		REQUIRE(localized.parse(example.source, "res://persian_constant.gd", false, true, true) == OK);
		GDScriptAnalyzer original_analyzer(&original);
		GDScriptAnalyzer localized_analyzer(&localized);
		CHECK(original_analyzer.analyze() != OK);
		CHECK(localized_analyzer.analyze() != OK);
		REQUIRE_FALSE(original.get_errors().is_empty());
		REQUIRE_FALSE(localized.get_errors().is_empty());
		const GDScriptParser::ParserError &source_error = original.get_errors().front()->get();
		const GDScriptParser::ParserError &localized_error = localized.get_errors().front()->get();
		CHECK(source_error.message.contains(example.detail));
		CHECK(localized_error.message.contains(String(example.translated_detail)));
		check_same_location(source_error, localized_error);
	}
}

TEST_CASE("[GDScriptLocalization] Token descriptions translate without translating language tokens") {
	TranslationFixture fixture;
	CHECK(GDScriptTokenizer::get_token_name(GDScriptTokenizer::Token::IDENTIFIER) == "Identifier");
	CHECK(GDScriptTokenizer::get_token_name(GDScriptTokenizer::Token::IDENTIFIER, true) == String(U"شناسه"));
	CHECK(GDScriptTokenizer::get_token_name(GDScriptTokenizer::Token::VAR, true) == "var");
	CHECK(GDScriptTokenizer::get_token_name(GDScriptTokenizer::Token::IF, true) == "if");
	CHECK(GDScriptTokenizer::get_token_name(GDScriptTokenizer::Token::COLON, true) == ":");
	GDScriptTokenizerText tokenizer;
	tokenizer.set_localize_errors(true);
	tokenizer.set_source_code("variable\n");
	const GDScriptTokenizer::Token identifier = tokenizer.scan();
	REQUIRE(identifier.type == GDScriptTokenizer::Token::IDENTIFIER);
	CHECK(String(identifier.literal) == "variable");
	CHECK(identifier.get_debug_name() == "identifier \"variable\"");
	CHECK(identifier.get_debug_name(true) == String(U"شناسهٔ «variable»"));
}

TEST_CASE("[GDScriptLocalization] Warning grammar translates while symbol names and codes remain stable") {
	TranslationFixture fixture;
	GDScriptWarning warning;
	warning.code = GDScriptWarning::SHADOWED_VARIABLE;
	warning.symbols = { "variable", "variable", "constant", "12" };
	const String source = warning.get_message();
	const String code = warning.get_name();
	CHECK(source == "The local variable \"variable\" is shadowing an already-declared constant at line 12 in the current class.");
	CHECK(warning.get_message(true) == String(U"متغیر محلی «variable» یک ثابت از پیش تعریف‌شده در خط 12 کلاس را می‌پوشاند."));
	CHECK(warning.get_name() == code);
	CHECK(warning.get_message() == source);
	warning.code = GDScriptWarning::SHADOWED_GLOBAL_IDENTIFIER;
	warning.symbols = { "variable", "variable", "global class defined in \"res://variable.gd\"" };
	CHECK(warning.get_message(true) == String(U"متغیر «variable» هم‌نام یک کلاس سراسری تعریف‌شده در «res://variable.gd» است."));
}

TEST_CASE("[GDScriptLocalization] Warnings promoted to parser errors use the selected locale") {
	TranslationFixture fixture;
	WarningSettingsScope warnings(GDScriptWarning::EMPTY_FILE, GDScriptWarning::ERROR);
	GDScriptParser source;
	GDScriptParser localized;
	REQUIRE(source.parse("", "res://persian_empty.gd", false) == OK);
	REQUIRE(localized.parse("", "res://persian_empty.gd", false, true, true) == OK);
	GDScriptLinter source_linter(source);
	GDScriptLinter localized_linter(localized);
	REQUIRE(source_linter.lint() == ERR_PARSE_ERROR);
	REQUIRE(localized_linter.lint() == ERR_PARSE_ERROR);
	REQUIRE_FALSE(source.get_errors().is_empty());
	REQUIRE_FALSE(localized.get_errors().is_empty());
	CHECK(source.get_errors().front()->get().message == "Empty script file. (Warning treated as error.)");
	CHECK(localized.get_errors().front()->get().message == String(U"فایل اسکریپت خالی است. (هشدار به‌عنوان خطا در نظر گرفته شد.)"));
	check_same_location(source.get_errors().front()->get(), localized.get_errors().front()->get());
}

TEST_CASE("[GDScriptLocalization] Editor validation opts in for both errors and warnings") {
	TranslationFixture fixture;
	WarningSettingsScope warning_settings(GDScriptWarning::UNUSED_VARIABLE, GDScriptWarning::WARN);
	GDScriptEditorLanguage *language = GDScriptEditorLanguage::get_singleton();
	REQUIRE(language != nullptr);
	List<EditorLanguage::ScriptError> errors;
	CHECK_FALSE(language->validate("var = 1\n", "res://persian_editor.gd", &errors, nullptr, nullptr, nullptr));
	REQUIRE_FALSE(errors.is_empty());
	CHECK(errors.front()->get().message == String(U"پس از «var» نام متغیر لازم است."));
	List<EditorLanguage::Warning> warnings;
	REQUIRE(language->validate("func test() -> void:\n\tvar variable := 1\n", "res://persian_editor.gd", nullptr, &warnings, nullptr, nullptr));
	bool found_unused = false;
	for (const EditorLanguage::Warning &warning : warnings) {
		if (warning.string_code == "UNUSED_VARIABLE") {
			found_unused = true;
			CHECK(warning.message == String(U"متغیر محلی «variable» استفاده نشده است. اگر عمدی است، نام «_variable» را به کار ببرید."));
			CHECK(warning.start_line == 2);
		}
	}
	CHECK(found_unused);
}

TEST_CASE("[GDScriptLocalization] Dependency error display never mutates shared cached diagnostics") {
	TranslationFixture fixture;
	struct TemporaryScripts {
		String dependency = TestUtils::get_temp_path("persian_dependency.gd");
		String dependent = TestUtils::get_temp_path("persian_dependent.gd");

		~TemporaryScripts() {
			GDScriptCache::remove_script(dependent);
			GDScriptCache::remove_script(dependency);
			DirAccess::remove_absolute(dependency);
		}
	} files;
	{
		Ref<FileAccess> file = FileAccess::open(files.dependency, FileAccess::WRITE);
		REQUIRE(file.is_valid());
		file->store_string("var = 1\n");
	}
	Error error = OK;
	Ref<GDScriptParserRef> cached = GDScriptCache::get_parser(files.dependency, GDScriptParserRef::PARSED, error);
	REQUIRE(cached.is_valid());
	REQUIRE(error == ERR_PARSE_ERROR);
	REQUIRE_FALSE(cached->get_parser()->get_errors().is_empty());
	const GDScriptParser::ParserError original = cached->get_parser()->get_errors().front()->get();
	const uint32_t original_hash = cached->get_source_hash();
	CHECK(original.message == "Expected variable name after \"var\".");
	List<EditorLanguage::ScriptError> errors;
	GDScriptEditorLanguage *language = GDScriptEditorLanguage::get_singleton();
	REQUIRE(language != nullptr);
	const String dependent_source = "extends \"" + files.dependency.c_escape() + "\"\n";
	CHECK_FALSE(language->validate(dependent_source, files.dependent, &errors, nullptr, nullptr, nullptr));
	bool dependency_displayed = false;
	for (const EditorLanguage::ScriptError &displayed : errors) {
		if (displayed.path == files.dependency) {
			dependency_displayed = true;
			CHECK(displayed.message == String(U"پس از «var» نام متغیر لازم است."));
			CHECK(displayed.start_line == original.start_line);
			CHECK(displayed.start_column == original.start_column);
			CHECK(displayed.end_line == original.end_line);
			CHECK(displayed.end_column == original.end_column);
		}
	}
	CHECK(dependency_displayed);
	CHECK(cached->get_parser()->get_errors().front()->get().message == original.message);
	CHECK(cached->get_source_hash() == original_hash);
	CHECK_FALSE(cached->get_parser()->is_localizing_errors());

	// A changed dependency must not be used to relabel the cached error's location.
	{
		Ref<FileAccess> file = FileAccess::open(files.dependency, FileAccess::WRITE);
		REQUIRE(file.is_valid());
		file->store_string("\nvar = 2\n");
	}
	errors.clear();
	CHECK_FALSE(language->validate(dependent_source, files.dependent, &errors, nullptr, nullptr, nullptr));
	dependency_displayed = false;
	for (const EditorLanguage::ScriptError &displayed : errors) {
		if (displayed.path == files.dependency) {
			dependency_displayed = true;
			CHECK(displayed.message == original.message);
			CHECK(displayed.start_line == original.start_line);
		}
	}
	CHECK(dependency_displayed);
	CHECK(cached->get_source_hash() == original_hash);
}

TEST_CASE("[GDScriptLocalization] Locale switching and missing messages fall back to source text") {
	TranslationFixture fixture;
	GDScriptWarning warning;
	warning.code = GDScriptWarning::EMPTY_FILE;
	CHECK(warning.get_message(true) == String(U"فایل اسکریپت خالی است."));
	fixture.domain->set_locale_override("en");
	CHECK(warning.get_message(true) == "Empty script file.");
	fixture.domain->set_locale_override("fa");
	warning.code = GDScriptWarning::INTEGER_DIVISION;
	CHECK(warning.get_message(true) == "Integer division. Decimal part will be discarded.");
}

} // namespace TestGDScriptLocalization

#endif // MODULE_GDSCRIPT_ENABLED && TOOLS_ENABLED && DEBUG_ENABLED
