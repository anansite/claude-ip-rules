# Claude 入口 IP 订阅

只收录 [Anthropic 官方入口网段](https://platform.claude.com/docs/en/api/ip-addresses#inbound-ip-addresses)。清单包含 IPv4 和 IPv6，不包含出站网段、ASN 或域名。

GitHub Actions 每天 UTC 03:17 拉取并校验。成功时更新 `status.json` 中的核验时间，即使 IP 没变。下载或校验失败时不提交，订阅保留上一版。

## Mihomo / FlClash

将以下片段合并到配置的 `rule-providers` 和 `rules` 中。把引用排在通用 TCP、UDP 和 MATCH 规则之前。

```yaml
rule-providers:
  anthropic-inbound:
    type: http
    behavior: ipcidr
    format: text
    url: https://raw.githubusercontent.com/anansite/claude-ip-rules/main/Claude-IP.list
    interval: 86400
    path: ./rules/anthropic-inbound.list

rules:
  - RULE-SET,anthropic-inbound,REJECT,no-resolve
```

参考 [Mihomo 规则集文档](https://wiki.metacubex.one/config/rule-providers/)。
