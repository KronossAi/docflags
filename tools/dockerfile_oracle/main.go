package main

import (
	"encoding/json"
	"fmt"
	"github.com/moby/buildkit/frontend/dockerfile/parser"
	"os"
)

type Row struct {
	Instruction string   `json:"instruction"`
	Args        []string `json:"args"`
	Json        bool     `json:"json"`
	Start       int      `json:"start"`
	End         int      `json:"end"`
	Flags       []string `json:"flags"`
}

func main() {
	p, err := parser.Parse(os.Stdin)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	result := []Row{}
	for _, n := range p.AST.Children {
		r := Row{n.Value, []string{}, n.Attributes["json"], n.StartLine, n.EndLine, n.Flags}
		for a := n.Next; a != nil; a = a.Next {
			r.Args = append(r.Args, a.Value)
		}
		result = append(result, r)
	}
	if err := json.NewEncoder(os.Stdout).Encode(result); err != nil {
		panic(err)
	}
}
