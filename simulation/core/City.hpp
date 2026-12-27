#pragma once
#include <charconv>
#include <cstdint>
#include <string_view>
#include <vector>

namespace UrbanX {
struct Segment {
    char layer;
    int eastCell, northCell;
    int e0, n0, e1, n1; // centimetres relative to OSM node 11142084213
};
inline constexpr std::string_view Revision =
    "UX05 REVIEW 421702fe7cc77389682cdf53c9f1e0d1769343cd44e006b510ea1785d67bc93c 11142084213 6400 50000 ";
inline constexpr double OriginEast = 430689.7544080587;
inline constexpr double OriginNorth = 4582938.882248016;
inline constexpr int StepUs = 50000;

inline std::uint32_t checksum(std::string_view data) {
    std::uint32_t crc = 0xffffffffu;
    for (unsigned char b : data) {
        crc ^= b;
        for (int i=0; i<8; ++i) crc = (crc>>1) ^ ((crc&1) ? 0xedb88320u : 0u);
    }
    return ~crc;
}

template<typename T>
inline bool field(std::string_view& data, T& value, char delimiter) {
    if (data.empty()) return false;
    auto end = data.data()+data.size();
    auto result = std::from_chars(data.data(),end,value);
    if (result.ec!=std::errc{} || result.ptr==end || *result.ptr!=delimiter) return false;
    data.remove_prefix(result.ptr-data.data()+1);
    return true;
}

// Transactional parser: retain the last good scene on any failure.
inline bool loadCity(std::string_view data, std::vector<Segment>& out) {
    if (data.size()>4000000 || data.substr(0,Revision.size())!=Revision) return false;
    data.remove_prefix(Revision.size());
    unsigned count=0;
    std::uint32_t crc=0;
    if (!field(data,count,' ') || !count || count>60000 || !field(data,crc,'\n') ||
        checksum(data)!=crc) return false;
    std::vector<Segment> parsed;
    parsed.reserve(count);
    bool road=false, building=false;
    while (!data.empty()) {
        if (parsed.size()>=count || data.size()<2 || data[1]!=' ') return false;
        Segment segment{};
        segment.layer=data[0];
        if (segment.layer=='R') road=true;
        else if (segment.layer=='B') building=true;
        else return false;
        data.remove_prefix(2);
        if (!field(data,segment.eastCell,' ') || !field(data,segment.northCell,' ')) return false;
        if (data.substr(0,8)=="osm:way:") data.remove_prefix(8);
        else if (data.substr(0,13)=="osm:relation:") data.remove_prefix(13);
        else return false;
        std::uint64_t id=0;
        if (!field(data,id,' ') || !id ||
            !field(data,segment.e0,' ') || !field(data,segment.n0,' ') ||
            !field(data,segment.e1,' ') || !field(data,segment.n1,'\n')) return false;
        auto fits=[](int c,int x){return c>=-3 && c<3 && x>=6400*c && x<=6400*(c+1);};
        if (!fits(segment.eastCell,segment.e0) || !fits(segment.eastCell,segment.e1) ||
            !fits(segment.northCell,segment.n0) || !fits(segment.northCell,segment.n1) ||
            (segment.e0==segment.e1 && segment.n0==segment.n1)) return false;
        parsed.push_back(segment);
    }
    if (parsed.size()!=count || !road || !building) return false;
    out.swap(parsed);
    return true;
}
}
