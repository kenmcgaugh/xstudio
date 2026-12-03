find_package(OpenColorIO CONFIG)

SET(LINK_DEPS
	xstudio::media_hook
	xstudio::utility
	xstudio::module
	xstudio::http_client
	OpenColorIO::OpenColorIO
)

create_plugin_with_alias(media_hook_js xstudio::media_hook::js ${XSTUDIO_GLOBAL_VERSION} "${LINK_DEPS}")
