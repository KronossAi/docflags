package main

import (
	"encoding/json"
	"fmt"
	"gopkg.in/yaml.v3"
	"os"
)

type Row struct {
	Line  int    `json:"line"`
	Value string `json:"value"`
	Style uint32 `json:"style"`
}

func get(n *yaml.Node, k string) *yaml.Node {
	if n == nil || n.Kind != yaml.MappingNode {
		return nil
	}
	for i := 0; i < len(n.Content); i += 2 {
		if n.Content[i].Value == k {
			return n.Content[i+1]
		}
	}
	return nil
}
func main() {
	var root yaml.Node
	if err := yaml.NewDecoder(os.Stdin).Decode(&root); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	rows := []Row{}
	jobs := get(root.Content[0], "jobs")
	if jobs != nil {
		for i := 1; i < len(jobs.Content); i += 2 {
			steps := get(jobs.Content[i], "steps")
			if steps == nil {
				continue
			}
			for _, s := range steps.Content {
				if r := get(s, "run"); r != nil && r.Kind == yaml.ScalarNode {
					rows = append(rows, Row{r.Line, r.Value, uint32(r.Style)})
				}
			}
		}
	}
	if err := json.NewEncoder(os.Stdout).Encode(rows); err != nil {
		panic(err)
	}
}
