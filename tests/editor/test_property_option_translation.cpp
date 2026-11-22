/**************************************************************************/
/*  test_property_option_translation.cpp                                  */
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

TEST_FORCE_LINK(test_property_option_translation)

#ifdef TOOLS_ENABLED

#include "core/object/callable_mp.h"
#include "core/string/translation.h"
#include "core/string/translation_server.h"
#include "editor/inspector/editor_properties.h"
#include "editor/inspector/editor_property_name_processor.h"
#include "editor/project_manager/quick_settings_dialog.h"
#include "editor/scene/gui/font_config_plugin.h"
#include "editor/settings/editor_settings.h"
#include "editor/translations/editor_translation.h"
#include "scene/gui/check_box.h"
#include "scene/gui/option_button.h"
#include "scene/gui/popup_menu.h"
#include "scene/resources/font.h"

namespace TestPropertyOptionTranslation {

// EditorProperty emits four arguments, while SignalWatcher supports up to three.
class PropertyChangeCapture : public Object {
	int count = 0;
	StringName property;
	Variant value;
	StringName field;
	bool changing = false;

public:
	void record(const StringName &p_property, const Variant &p_value, const StringName &p_field, bool p_changing) {
		count++;
		property = p_property;
		value = p_value;
		field = p_field;
		changing = p_changing;
	}

	void watch(EditorProperty *p_property) {
		p_property->connect("property_changed", callable_mp(this, &PropertyChangeCapture::record));
	}

	void check(const StringName &p_property, const Variant &p_value) const {
		CHECK(count == 1);
		CHECK(property == p_property);
		CHECK(value == p_value);
		CHECK(field == StringName());
		CHECK_FALSE(changing);
	}
};

struct TranslationFixture {
	Ref<TranslationDomain> properties = TranslationServer::get_singleton()->get_property_domain();
	Ref<TranslationDomain> editor = TranslationServer::get_singleton()->get_editor_domain();
	HashSet<Ref<Translation>> original_properties = properties->get_translations();
	HashSet<Ref<Translation>> original_editor = editor->get_translations();
	String original_property_locale = properties->get_locale_override();
	String original_editor_locale = editor->get_locale_override();

	TranslationFixture() {
		properties->clear();
		editor->clear();
		properties->set_locale_override("fa");
		editor->set_locale_override("fa");

		Ref<Translation> labels;
		labels.instantiate();
		labels->set_locale("fa");
		labels->add_message("Enabled", String(U"فعال"));
		labels->add_message("Disabled", String(U"غیرفعال"));
		labels->add_message("Alias", String(U"نام مستعار"));
		labels->add_message("Modern", String(U"نوین"));
		labels->add_message("Custom", String(U"سفارشی"));
		labels->add_message("Light", String(U"نور"));
		labels->add_message("Auto (Light)", String(U"خودکار (نور)"));
		labels->add_message("Cross", String(U"ضرب برداری"));
		labels->add_message("Back", String(U"بازگشتی"));
		labels->add_message("Floor", String(U"زمین"));
		labels->add_message("Round", String(U"گرد"));
		properties->add_translation(labels);

		Ref<Translation> patterns;
		patterns.instantiate();
		patterns->set_locale("fa");
		patterns->add_message("Auto (%s)", String(U"خودکار (%s)"));
		patterns->add_message("Screen %s", String(U"نمایشگر %s"));
		patterns->add_message("Persian", String(U"فارسی"));
		patterns->add_message("English", String(U"انگلیسی"));
		patterns->add_message("Iran", String(U"ایران"));
		patterns->add_message("Light", String(U"روشن"), "Theme brightness");
		patterns->add_message("Light", String(U"سبک"), "Font hinting");
		patterns->add_message("Light (Except Pixel Fonts)", String(U"سبک (به‌جز قلم‌های پیکسلی)"), "Font hinting");
		patterns->add_message("Cross", String(U"صلیبی"), "Mouse cursor");
		patterns->add_message("Cross", String(U"متقاطع"), "Quad mesh shape");
		patterns->add_message("Back", String(U"پشت"), "Face culling");
		patterns->add_message("Floor", String(U"گرد کردن رو به پایین"));
		patterns->add_message("Round", String(U"گرد کردن"));
		editor->add_translation(patterns);
	}

	~TranslationFixture() {
		properties->clear();
		editor->clear();
		for (const Ref<Translation> &translation : original_properties) {
			properties->add_translation(translation);
		}
		for (const Ref<Translation> &translation : original_editor) {
			editor->add_translation(translation);
		}
		properties->set_locale_override(original_property_locale);
		editor->set_locale_override(original_editor_locale);
	}
};

static OptionButton *find_option_button(Node *p_parent) {
	if (OptionButton *button = Object::cast_to<OptionButton>(p_parent)) {
		return button;
	}
	for (Node *child : p_parent->iterate_children()) {
		if (OptionButton *button = find_option_button(child)) {
			return button;
		}
	}
	return nullptr;
}

TEST_CASE("[Editor][PropertyOptionTranslation] Dynamic labels and unknown identifiers") {
	TranslationFixture fixture;
	CHECK(EditorPropertyNameProcessor::translate_option_name("Enabled") == String(U"فعال"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Auto (Enabled)") == String(U"خودکار (فعال)"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Auto (125%)") == String(U"خودکار (125%)"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Screen 12") == String(U"نمایشگر 12"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Screen Shader") == "Screen Shader");
	CHECK(EditorPropertyNameProcessor::translate_option_name("Vulkan") == "Vulkan");
	CHECK(get_editor_locale_name("fa_IR") == String(U"فارسی, ایران"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("[en] English") == String(U"[en] انگلیسی"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Auto (English)") == String(U"خودکار (انگلیسی)"));
}

TEST_CASE("[Editor][PropertyOptionTranslation] Shared captions follow enum meaning") {
	TranslationFixture fixture;
	CHECK(EditorPropertyNameProcessor::translate_option_name("Cross", "mouse_default_cursor_shape") == String(U"صلیبی"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Cross", "shape") == String(U"متقاطع"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Cross", "operator") == String(U"ضرب برداری"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Back", "cull_mode") == String(U"پشت"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Back", "transition_type") == String(U"بازگشتی"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Back", "playback_auto_capture_transition_type") == String(U"بازگشتی"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Floor", "function") == String(U"گرد کردن رو به پایین"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Round", "function") == String(U"گرد کردن"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Floor") == String(U"زمین"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Round", "joint_mode") == String(U"گرد"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Round", "begin_cap_mode") == String(U"گرد"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Round", "end_cap_mode") == String(U"گرد"));
}

TEST_CASE("[Editor][PropertyOptionTranslation] Integer aliases preserve explicit values") {
	TranslationFixture fixture;
	EditorPropertyEnum *property = memnew(EditorPropertyEnum);
	property->setup({ "Disabled:-3", "Enabled:7", "Alias:7" }, true);
	OptionButton *options = property->get_option_button();
	CHECK(options->get_item_count() == 2);
	for (int index = 0; index < options->get_item_count(); index++) {
		const int64_t value = options->get_item_metadata(index);
		if (value == -3) {
			CHECK(options->get_item_text(index) == String(U"غیرفعال"));
		} else {
			CHECK(value == 7);
			CHECK(options->get_item_text(index) == String(U"فعال, نام مستعار"));
			PropertyChangeCapture changes;
			changes.watch(property);
			options->emit_signal("item_selected", index);
			changes.check(StringName(), int64_t(7));
		}
	}
	memdelete(property);
}

TEST_CASE("[Editor][PropertyOptionTranslation] Light captions follow property meaning") {
	TranslationFixture fixture;
	CHECK(EditorPropertyNameProcessor::translate_option_name("Light") == String(U"نور"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Light", "interface/theme/color_preset") == String(U"روشن"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Light", "interface/theme/icon_and_font_color") == String(U"روشن"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Light", "hinting") == String(U"سبک"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Auto (Light)", "interface/editor/fonts/font_hinting") == String(U"خودکار (سبک)"));
	CHECK(EditorPropertyNameProcessor::translate_option_name("Light (Except Pixel Fonts)", "hinting") == String(U"سبک (به‌جز قلم‌های پیکسلی)"));

	EditorSettings *settings = EditorSettings::get_singleton();
	const Variant original_localize = settings->get("interface/editor/localization/localize_settings");
	settings->set("interface/editor/localization/localize_settings", true);
	EditorProperty *theme = EditorInspectorDefaultPlugin::get_editor_for_property(settings, Variant::STRING,
			"interface/theme/color_preset", PROPERTY_HINT_ENUM, "Light", PROPERTY_USAGE_DEFAULT);
	OptionButton *theme_options = find_option_button(theme);
	REQUIRE(theme_options != nullptr);
	CHECK(theme_options->get_item_text(0) == String(U"روشن"));
	CHECK(String(theme_options->get_item_metadata(0)) == "Light");
	memdelete(theme);

	EditorProperty *hinting = EditorInspectorDefaultPlugin::get_editor_for_property(settings, Variant::INT,
			"gui/theme/default_font_hinting", PROPERTY_HINT_ENUM, "Light:1", PROPERTY_USAGE_DEFAULT);
	OptionButton *hinting_options = find_option_button(hinting);
	REQUIRE(hinting_options != nullptr);
	CHECK(hinting_options->get_item_text(0) == String(U"سبک"));
	CHECK(int64_t(hinting_options->get_item_metadata(0)) == 1);
	memdelete(hinting);
	settings->set("interface/editor/localization/localize_settings", original_localize);
}

TEST_CASE("[Editor][PropertyOptionTranslation] String selection emits original serialized value") {
	TranslationFixture fixture;
	EditorPropertyTextEnum *property = memnew(EditorPropertyTextEnum);
	property->setup({ "Disabled", "Enabled" }, {}, false, false, true);
	OptionButton *options = find_option_button(property);
	REQUIRE(options != nullptr);
	CHECK(options->get_item_text(1) == String(U"فعال"));
	CHECK(String(options->get_item_metadata(1)) == "Enabled");
	PropertyChangeCapture changes;
	changes.watch(property);
	options->emit_signal("item_selected", 1);
	changes.check(StringName(), "Enabled");
	memdelete(property);

	EditorPropertyTextEnum *verbatim = memnew(EditorPropertyTextEnum);
	verbatim->setup({ "Disabled", "Enabled" });
	CHECK(find_option_button(verbatim)->get_item_text(1) == "Enabled");
	memdelete(verbatim);
}

static void collect_checkboxes(Node *p_parent, Vector<CheckBox *> &r_boxes) {
	if (CheckBox *box = Object::cast_to<CheckBox>(p_parent)) {
		r_boxes.push_back(box);
	}
	for (Node *child : p_parent->iterate_children()) {
		collect_checkboxes(child, r_boxes);
	}
}

TEST_CASE("[Editor][PropertyOptionTranslation] Flags keep explicit bit masks") {
	TranslationFixture fixture;
	// Plain metadata exercises the stored flags without requiring an EditorNode
	// singleton for scene-node override/pinning state.
	Object *object = memnew(Object);
	object->set_meta("flags", 1);
	EditorPropertyFlags *property = memnew(EditorPropertyFlags);
	property->set_object_and_property(object, "metadata/flags");
	property->setup({ "None:0", "Disabled:1", "Enabled:8" }, true);
	Vector<CheckBox *> boxes;
	collect_checkboxes(property, boxes);
	REQUIRE(boxes.size() == 2);
	CHECK(boxes[0]->get_text() == String(U"غیرفعال"));
	CHECK(boxes[1]->get_text() == String(U"فعال"));
	PropertyChangeCapture changes;
	changes.watch(property);
	boxes[1]->set_pressed(true);
	boxes[1]->emit_signal("pressed");
	changes.check("metadata/flags", 9);
	memdelete(property);
	memdelete(object);
}

static OptionButton *find_option_with_value(Node *p_parent, const String &p_value, int &r_index) {
	if (OptionButton *button = Object::cast_to<OptionButton>(p_parent)) {
		for (int i = 0; i < button->get_item_count(); i++) {
			const Variant value = button->get_item_metadata(i);
			if (value.get_type() == Variant::STRING && String(value) == p_value) {
				r_index = i;
				return button;
			}
		}
	}
	for (Node *child : p_parent->iterate_children()) {
		if (OptionButton *button = find_option_with_value(child, p_value, r_index)) {
			return button;
		}
	}
	return nullptr;
}

TEST_CASE("[Editor][PropertyOptionTranslation] Quick Settings captions preserve original values") {
	TranslationFixture fixture;
	EditorSettings *settings = EditorSettings::get_singleton();
	const Variant original_localize = settings->get("interface/editor/localization/localize_settings");
	const Variant original_language = settings->get("interface/editor/localization/editor_language");
	const Variant original_style = settings->get("interface/theme/style");
	const Variant original_theme = settings->get("interface/theme/color_preset");
	settings->set("interface/editor/localization/localize_settings", true);
	settings->set("interface/editor/localization/editor_language", "en");
	settings->set("interface/theme/style", "Modern");
	settings->set("interface/theme/color_preset", "Custom");

	QuickSettingsDialog *dialog = memnew(QuickSettingsDialog);
	int index = -1;
	OptionButton *language = find_option_with_value(dialog, "en", index);
	REQUIRE(language != nullptr);
	CHECK(language->get_item_text(index) == String(U"[en] انگلیسی"));
	CHECK(language->get_selected() == index);

	OptionButton *style = find_option_with_value(dialog, "Modern", index);
	REQUIRE(style != nullptr);
	CHECK(style->get_item_text(index) == String(U"نوین"));
	CHECK(style->get_text() == String(U"نوین"));

	OptionButton *theme = find_option_with_value(dialog, "Custom", index);
	REQUIRE(theme != nullptr);
	CHECK(theme->get_item_text(index) == String(U"سفارشی"));
	CHECK(theme->get_text() == String(U"سفارشی"));
	OptionButton *light_theme = find_option_with_value(dialog, "Light", index);
	REQUIRE(light_theme == theme);
	CHECK(light_theme->get_item_text(index) == String(U"روشن"));

	settings->set("interface/editor/localization/localize_settings", false);
	dialog->notification(Node::NOTIFICATION_TRANSLATION_CHANGED);
	CHECK(style->get_text() == "Modern");
	CHECK(theme->get_text() == "Custom");
	CHECK(String(style->get_item_metadata(style->get_selected())) == "Modern");
	CHECK(String(theme->get_item_metadata(theme->get_selected())) == "Custom");
	memdelete(dialog);

	settings->set("interface/editor/localization/localize_settings", original_localize);
	settings->set("interface/editor/localization/editor_language", original_language);
	settings->set("interface/theme/style", original_style);
	settings->set("interface/theme/color_preset", original_theme);
}

TEST_CASE("[Editor][PropertyOptionTranslation] Font family selection emits the original identifier") {
	TranslationFixture fixture;
	Ref<SystemFont> font;
	font.instantiate();
	font->set_font_names(PackedStringArray());
	EditorPropertyFontNamesArray *property = memnew(EditorPropertyFontNamesArray);
	property->set_object_and_property(font.ptr(), "font_names");
	property->setup(Variant::PACKED_STRING_ARRAY, "");
	property->update_property();

	PopupMenu *fonts = nullptr;
	for (Node *child : property->iterate_children()) {
		PopupMenu *popup = Object::cast_to<PopupMenu>(child);
		if (popup && popup->get_item_count() > 0 && popup->get_item_metadata(0) == Variant("Sans-Serif")) {
			fonts = popup;
			break;
		}
	}
	REQUIRE(fonts != nullptr);
	// Display translation and menu IDs must not become font-family names.
	fonts->set_item_text(0, String(U"بدون سریف"));
	fonts->set_item_id(0, 197);
	PropertyChangeCapture changes;
	changes.watch(property);
	fonts->emit_signal("id_pressed", 197);
	PackedStringArray expected_names;
	expected_names.push_back("Sans-Serif");
	changes.check("font_names", expected_names);
	memdelete(property);
}

TEST_CASE("[Editor][PropertyOptionTranslation] Script variables and raw style stay verbatim") {
	TranslationFixture fixture;
	EditorSettings *settings = EditorSettings::get_singleton();
	settings->set("interface/inspector/default_property_name_style", EditorPropertyNameProcessor::STYLE_LOCALIZED);
	Object *object = memnew(Object);
	EditorProperty *property = EditorInspectorDefaultPlugin::get_editor_for_property(object, Variant::INT,
			"custom_option", PROPERTY_HINT_ENUM, "Disabled,Enabled", PROPERTY_USAGE_DEFAULT | PROPERTY_USAGE_SCRIPT_VARIABLE);
	CHECK(find_option_button(property)->get_item_text(1) == "Enabled");
	memdelete(property);

	settings->set("interface/inspector/default_property_name_style", EditorPropertyNameProcessor::STYLE_RAW);
	property = EditorInspectorDefaultPlugin::get_editor_for_property(object, Variant::INT,
			"native_option", PROPERTY_HINT_ENUM, "Disabled,Enabled", PROPERTY_USAGE_DEFAULT);
	CHECK(find_option_button(property)->get_item_text(1) == "Enabled");
	memdelete(property);
	memdelete(object);

	settings->set("interface/editor/localization/localize_settings", false);
	property = EditorInspectorDefaultPlugin::get_editor_for_property(settings, Variant::INT,
			"native_option", PROPERTY_HINT_ENUM, "Disabled,Enabled", PROPERTY_USAGE_DEFAULT);
	CHECK(find_option_button(property)->get_item_text(1) == "Enabled");
	memdelete(property);
}

} // namespace TestPropertyOptionTranslation

#endif // TOOLS_ENABLED
