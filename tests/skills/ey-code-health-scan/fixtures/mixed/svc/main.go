package main

import "fmt"

func (s *Server) Handle(code int) (int, error) {
	if code > 0 && code < 600 {
		return code, nil
	}
	go func() { fmt.Println("x") }()
	return 0, nil
}
