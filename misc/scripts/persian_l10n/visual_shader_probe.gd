# Appended to the temporary EditorPlugin used by smoke_persian_package.py.
# Exercise actual editor controls, including user text that matches a catalog key.
func _visual_shader_descendants(node: Node) -> Array[Node]:
	var result: Array[Node] = [node]
	for child in node.get_children(true):
		result.append_array(_visual_shader_descendants(child))
	return result

func _verify_visual_shader_ui(failures: Array[String]) -> void:
	var domain := TranslationServer.get_or_add_domain("godot.editor")
	var property_domain := TranslationServer.get_or_add_domain("godot.properties")
	var shader := VisualShader.new()
	shader.set_mode(Shader.MODE_SPATIAL)
	var constant := VisualShaderNodeFloatConstant.new()
	constant.constant = 0.5
	shader.add_node(VisualShader.TYPE_FRAGMENT, constant, Vector2.ZERO, 2)
	shader.add_node(VisualShader.TYPE_FRAGMENT, VisualShaderNodeMix.new(), Vector2(300, 0), 3)
	var parameter := VisualShaderNodeFloatParameter.new()
	parameter.parameter_name = "User_parameter"
	shader.add_node(VisualShader.TYPE_FRAGMENT, parameter, Vector2(0, 250), 4)
	var frame := VisualShaderNodeFrame.new()
	frame.title = "Color"
	shader.add_node(VisualShader.TYPE_FRAGMENT, frame, Vector2(600, 250), 5)
	for index in 2:
		await get_tree().process_frame
	var source_before := shader.code
	EditorInterface.edit_resource(shader)
	for index in 8:
		await get_tree().process_frame
	var base := EditorInterface.get_base_control()
	var editor: Control
	for control in _visual_shader_descendants(base):
		if control.get_class() == "VisualShaderEditor":
			editor = control
			break
	if editor == null:
		failures.append("Visual Shader editor did not open")
		return
	var selected_fragment := false
	for control in _visual_shader_descendants(editor):
		if control is OptionButton and control.item_count == 3 and control.get_item_text(1) == domain.translate("Fragment"):
			control.select(1)
			control.item_selected.emit(1)
			selected_fragment = true
			break
	if not selected_fragment:
		failures.append("Visual Shader fragment selector missing")
	for index in 4:
		await get_tree().process_frame
	var graph_nodes: Dictionary = {}
	for control in _visual_shader_descendants(editor):
		if control is GraphNode or control is GraphFrame:
			graph_nodes[str(control.name)] = control
	if not graph_nodes.has("2") or graph_nodes["2"].title != domain.translate("FloatConstant"):
		failures.append("Visual Shader built-in node title")
	if TranslationServer.get_tool_locale() == "fa" and domain.translate("FloatConstant") == "FloatConstant":
		failures.append("Visual Shader title translation is absent")
	var found_weight := false
	if graph_nodes.has("3"):
		for control in _visual_shader_descendants(graph_nodes["3"]):
			if control is Label and control.text == domain.translate("weight"):
				found_weight = true
	if not found_weight:
		failures.append("Visual Shader descriptive port label")
	var preserved_user_title := false
	if graph_nodes.has("5") and graph_nodes["5"].title == "Color":
		for control in graph_nodes["5"].get_titlebar_hbox().get_children():
			if control is Label and control.text == "Color" and control.auto_translate_mode == Node.AUTO_TRANSLATE_MODE_DISABLED:
				preserved_user_title = true
	if not preserved_user_title:
		failures.append("Visual Shader user-authored frame title was translated")
	var found_mode := false
	for control in _visual_shader_descendants(base):
		if control.get_class() == "EditorPropertyVisualShaderMode":
			for option in _visual_shader_descendants(control):
				if option is OptionButton and option.item_count == 6:
					found_mode = true
					if option.get_item_text(0) != property_domain.translate("Spatial"):
						failures.append("Visual Shader mode label")
					for index in option.item_count:
						if option.get_item_id(index) != index:
							failures.append("Visual Shader mode identifier changed")
	if not found_mode:
		failures.append("Visual Shader mode control missing")
	if shader.code != source_before or parameter.parameter_name != "User_parameter" or frame.title != "Color":
		failures.append("Visual Shader display changed resource code or user identifiers")
