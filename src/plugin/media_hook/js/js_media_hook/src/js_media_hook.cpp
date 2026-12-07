// SPDX-License-Identifier: Apache-2.0
#include <filesystem>

#include <regex>

#include <OpenColorIO/OpenColorIO.h> //NOLINT
#include <caf/actor_registry.hpp>
#include <cpp-httplib/httplib.h>

#ifdef __apple__
#undef nil
#endif

#include "xstudio/media_hook/media_hook.hpp"
#include "xstudio/utility/helpers.hpp"
#include "xstudio/utility/json_store.hpp"

namespace fs   = std::filesystem;
namespace OCIO = OCIO_NAMESPACE;

using namespace xstudio;
using namespace xstudio::media_hook;
using namespace xstudio::utility;
using namespace std::string_literals;

namespace {

const auto VersionRE =
    std::regex(R"((([A-Z]{3})([0-9]{4})_(comp|precomp|color|anim|previs|postvis|dev|layout|prod|howto)_([A-Z]{3})_v([0-9]{4}))(:?_([a-zA-Z0-9]+)(?:_([a-zA-Z0-9]+))?)?)");

} // anonymous namespace

class JSMediaHook : public MediaHook {
  public:
    ~JSMediaHook() override = default;

    JSMediaHook() : MediaHook("JS") {
        // this is important as we want our packaged js-default.ocio
        // to be the fallback config. Otherwise we would need to explicitly
        // set the "ocio_config" to the full location of the js-default.ocio
        // which would break portability between linux and mac.
        unsetenv("OCIO");
    }

/*
    utility::JsonStore
    modify_clip_metadata(
        const utility::JsonStore &clip_metadata,
        const utility::JsonStore &media_metadata) override {
        return utility::JsonStore();
    }

    std::optional<media::MediaDetail>
    modify_media_detail(const media::MediaDetail &detail, const caf::uri &uri) override {
        return {};
    }

    std::optional<utility::MediaReference>
    modify_media_reference(
        const utility::MediaReference &mr, const utility::JsonStore &jsn) override {
        return {};
    }
*/

    std::vector<std::tuple<std::string, caf::uri, FrameList>>
    gather_media_sources(
        const std::vector<utility::MediaReference> &media_source_refs, // extend and/or reorder this in your plugin
        const std::vector<std::string> &media_source_names,  // change, extend and/or reorder this in your plugin
        std::string &preferred_source) override { // indicate the name of the source you want to set on the media item (unused)

        if (media_source_refs.empty()) {
            spdlog::error("{} medis_source_refs is empty", __PRETTY_FUNCTION__);
            return {};
        }

        const auto &mr = media_source_refs[0];
        const auto path_fs = fs::path(uri_to_posix_path(mr.uri()));
        const auto stem_fs = path_fs.stem();
        const auto ext_fs = path_fs.extension();

        // only keep everything up to the first '.' (if any)
        auto stem = stem_fs.string();
        if (auto dotpos = stem.find('.'); dotpos != std::string::npos)
            stem.erase(dotpos);
        
        // remove the leading '.'
        auto ext = ext_fs.string();
        if (ext.starts_with('.'))
            ext.erase(0, 1);

        auto results = std::vector<std::tuple<std::string, caf::uri, FrameList>>();

        // does this match the JS naming convention for submitted versions?
        auto match = std::smatch();
        if (std::regex_match(stem, match, VersionRE)) {

            const auto base = match[1].str(); 
            auto suffix = std::string();

            if (match[10].str().empty()) {
                const auto tmp = match[8].str();
                if (tmp == "vfx" or tmp == "h264" or tmp == "v1")
                    suffix = tmp;
            } else {
                suffix = match[10].str();
            }
                    
            auto source_name = to_upper(ext);
            auto source_uri = mr.uri();
            auto source_fl = mr.frame_list();

            // To avoid conflicts between our h264 and vfx quicktimes,
            // reserver MOV for the h264 one and VFX for the vfx one.
            // TODO: modify session_actor to allow renaming of existing
            // sources from these results.
            if (source_name == "MOV" and not suffix.empty()) {
                source_name += "_" + suffix;
            }

            // add the existing source
            //results.emplace_back(source_name, source_uri, source_fl);

            auto base_path_fs = path_fs.parent_path();
            if (ext != "exr")
                base_path_fs /= base;

            if (source_name != "MOV_h264") {
                auto test_path_fs = base_path_fs;
                test_path_fs += "_h264.mov";
                if (fs::exists(test_path_fs) and fs::is_regular_file(test_path_fs)) {
                    results.emplace_back("MOV_h624", posix_path_to_uri(test_path_fs), FrameList());
                }
            }

            if (source_name != "MOV_vfx") {
                auto test_path_fs = base_path_fs;
                test_path_fs += "_vfx.mov";
                if (fs::exists(test_path_fs) and fs::is_regular_file(test_path_fs)) {
                    results.emplace_back("MOV_vfx", posix_path_to_uri(test_path_fs), FrameList());
                }
            }

            if (source_name != "MXF") {
                auto test_path_fs = base_path_fs;
                test_path_fs += "_v1.mxf";
                if (fs::exists(test_path_fs) and fs::is_regular_file(test_path_fs)) {
                    results.emplace_back("MXF", posix_path_to_uri(test_path_fs), FrameList());
                }
            }

            if (source_name != "EXR") {
                if (fs::exists(base_path_fs) and fs::is_directory(base_path_fs)) {
                    auto test_path_fs = base_path_fs / base;
                    test_path_fs += ".{:04d}.exr";
                    const auto uri = posix_path_to_uri(test_path_fs.string());
                    results.emplace_back("EXR", uri, FrameList(uri));
                }
            }
        }

        return results;
    }

    utility::JsonStore
    modify_metadata(
        const utility::MediaReference &mr, const utility::JsonStore &metadata) override {
        utility::JsonStore result = metadata;

        if (not metadata.contains("metadata")) {
            // the file's metadata hasn't finshed reading yet,
            // so bail early assuming we'll get called again
            // once the metadata has been populated
            return result;
        }

        const auto uri_frame = mr.pick_representative_frame();
        if (not uri_frame)
            return result;

        const auto path = uri_to_posix_path(uri_frame->first);

        const auto path_fs = fs::path(path);
        const auto ext = path_fs.extension().string();
        const auto stem = path_fs.stem().string();

        auto cp = R"({})"_json;
        cp["path"] = path;

        auto context = R"({})"_json;
        auto space = ""s;

        // Test if this matches the JS naming convention
        // for subbmitted versions and is exr media
        auto match = std::smatch();
        if (ext == ".exr" and std::regex_search(stem, match, VersionRE)) {
            cp["input_colorspace"] = OCIO::ROLE_SCENE_LINEAR;

            const auto base = match[1].str(); 
            const auto cdl_fs = path_fs.parent_path() / "support_files" / (base + ".cdl");
            cp["ocio_context"]["CDL"] = cdl_fs.string();
        } else {
            // Assume non-exr version media is in display-referred Rec.709
            cp["untonemapped_colorspace"] = "Rec.1886 Rec.709 - Display";
            cp["untonemapped_view"] = "Un-tone-mapped";
        }

        result["colour_pipeline"] = cp;

        return result;
    }
};

extern "C" {
plugin_manager::PluginFactoryCollection *plugin_factory_collection_ptr() {
    return new plugin_manager::PluginFactoryCollection(
        std::vector<std::shared_ptr<plugin_manager::PluginFactory>>(
            {std::make_shared<MediaHookPlugin<MediaHookActor<JSMediaHook>>>(
                Uuid("f547232c-bfd7-45ad-9f17-f260299b6dae"),
                "JSMediaHook",
                "JS",
                "JS Media Hook",
                semver::version("0.0.0"))}));
}
}
