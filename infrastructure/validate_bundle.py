"""Check wiring between the root CloudFormation template and nested templates."""

import re
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parent


class CloudFormationLoader(yaml.SafeLoader):
    pass


def intrinsic(loader, _tag, node):
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return loader.construct_mapping(node)


CloudFormationLoader.add_multi_constructor("!", intrinsic)


def read(path):
    return yaml.load(path.read_text(encoding="utf-8"), Loader=CloudFormationLoader)


def main():
    root_text = (ROOT / "template.yaml").read_text(encoding="utf-8")
    root = read(ROOT / "template.yaml")
    modules = {}
    for name, resource in root["Resources"].items():
        if resource["Type"] != "AWS::CloudFormation::Stack":
            continue
        filename = resource["Properties"]["TemplateURL"].split("/")[-1]
        path = ROOT / "templates" / filename
        assert path.is_file(), f"Missing nested template: {filename}"
        child = read(path)
        supplied = set(resource["Properties"].get("Parameters", {}))
        declared = set(child.get("Parameters", {}))
        assert not supplied - declared, f"{name}: unknown parameters {supplied - declared}"
        required = {key for key, value in child.get("Parameters", {}).items()
                    if "Default" not in value}
        assert not required - supplied, f"{name}: missing parameters {required - supplied}"
        modules[name] = child

    for stack, output in re.findall(r"!GetAtt\s+(\w+)\.Outputs\.(\w+)", root_text):
        assert stack in modules, f"Unknown nested stack: {stack}"
        assert output in modules[stack].get("Outputs", {}), f"{stack}: missing output {output}"

    vpc = modules["Network"]["Resources"]
    nat_subnet = vpc["NatGateway"]["Properties"]["SubnetId"]
    alb_subnets = {
        vpc["PublicSubnetAAssociation"]["Properties"]["SubnetId"],
        vpc["PublicSubnetBAssociation"]["Properties"]["SubnetId"],
    }
    assert nat_subnet not in alb_subnets, "NAT return route must not intercept ALB traffic"

    firewall = modules["NetworkFirewall"]["Resources"]
    for zone in ("A", "B"):
        inbound = firewall[f"GatewayToAlb{zone}"]["Properties"]
        outbound = firewall[f"AlbToFirewall{zone}"]["Properties"]
        assert inbound["DestinationCidrBlock"] == f"PublicSubnet{zone}Cidr"
        assert outbound["RouteTableId"] == f"AlbRouteTable{zone}Id"
        assert f"Firewall{zone}.EndpointIds" in str(inbound["VpcEndpointId"])
        assert f"Firewall{zone}.EndpointIds" in str(outbound["VpcEndpointId"])

    waf_rules = modules["WebFirewall"]["Resources"]["WebAcl"]["Properties"]["Rules"]
    assert len({rule["Priority"] for rule in waf_rules}) == len(waf_rules)
    assert {rule["Name"] for rule in waf_rules} >= {"BlockKnownIp", "LimitLoginAttempts", "AWSCommonRules", "AWSSqliRules"}

    print(f"Nested stack wiring and security routes OK: {len(modules)} modules, {len(modules) + 1} templates")


if __name__ == "__main__":
    main()
