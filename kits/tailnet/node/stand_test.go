package main

import (
	"bufio"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http/httptest"
	"os"
	"slices"
	"strconv"
	"strings"
	"testing"
	"time"

	"tailscale.com/tailcfg"
	"tailscale.com/tsnet"
	"tailscale.com/tstest/integration"
	"tailscale.com/tstest/integration/testcontrol"
	"tailscale.com/types/logger"
)

// TestStand is a tailnet with no Tailscale: try.py starts it, reads its address and gives it orders by lines, each answered by one.
func TestStand(t *testing.T) {
	if os.Getenv("STAND") == "" {
		t.Skip("try.py runs it")
	}
	control := &testcontrol.Server{DERPMap: integration.RunDERPAndSTUN(t, logger.Discard, "127.0.0.1"), MagicDNSDomain: "stand.ts.net", AllOnline: true, AllNodesSameUser: true, Logf: logger.Discard}
	control.HTTPTestServer = httptest.NewUnstartedServer(control)
	control.HTTPTestServer.Start()
	defer control.HTTPTestServer.Close()
	fmt.Println("STAND", control.HTTPTestServer.URL)
	for from := bufio.NewScanner(os.Stdin); from.Scan(); {
		order, word, _ := strings.Cut(from.Text(), " ")
		done := true
		switch order {
		case "logins": // who each machine is
			all := []map[string]string{}
			for _, one := range control.AllNodes() {
				// the stand-in names each user so
				all = append(all, map[string]string{"name": one.Hostinfo.Hostname(), "login": fmt.Sprintf("user-%d@fake-control.example.net", one.User)})
			}
			said, _ := json.Marshal(all)
			fmt.Println("STAND", string(said))
			continue
		case "same": // whether the next machine has the login of the others
			control.AllNodesSameUser = word == "yes"
		case "asks": // whether the next machine waits for a sign-in
			control.RequireAuth = word == "yes"
		case "signs":
			done = control.CompleteAuth(word)
			for range 100 { // a new sign-in takes the place of the old one, and only then ends no more
				ending := slices.DeleteFunc(control.AllNodes(), func(one *tailcfg.Node) bool { return one.KeyExpiry.IsZero() })
				if len(ending) == 1 {
					ending[0].KeyExpiry = time.Time{}
					control.UpdateNode(ending[0])
				}
				if len(ending) < 2 {
					break
				}
				time.Sleep(50 * time.Millisecond)
			}
		case "ends": // in how many hours the sign-in of each machine ends
			hours, err := strconv.Atoi(word)
			done = err == nil
			for _, one := range control.AllNodes() {
				one.KeyExpiry = time.Now().Add(time.Duration(hours) * time.Hour)
				control.UpdateNode(one)
			}
		case "tag":
			done = false
			for _, one := range control.AllNodes() {
				if one.Hostinfo.Hostname() == word {
					one.Tags = []string{"tag:server"}
					control.UpdateNode(one)
					done = true
				}
			}
		}
		fmt.Println("STAND", done)
	}
}

// TestDevice is a device with no furb, such as a phone: it carries stdin and stdout to an address of the tailnet, and is there under its own name.
func TestDevice(t *testing.T) {
	to := os.Getenv("DEVICE_DIALS")
	if to == "" {
		t.Skip("try.py runs it")
	}
	quiet := func(string, ...any) {}
	s := &tsnet.Server{Dir: os.Getenv("DEVICE_DIR"), Hostname: os.Getenv("DEVICE_NAME"), ControlURL: os.Getenv("FURB_TAILNET_CONTROL"), Logf: quiet, UserLogf: quiet}
	ctx, over := context.WithTimeout(context.Background(), time.Minute)
	defer over()
	if _, err := s.Up(ctx); err != nil {
		t.Fatal(err)
	}
	fmt.Println("UP")
	from := bufio.NewReader(os.Stdin)
	from.ReadString('\n') // the word to go on
	c, err := s.Dial(ctx, "tcp", to)
	if err != nil {
		t.Fatal(err)
	}
	go io.Copy(c, from)
	io.Copy(os.Stdout, c)
	os.Exit(0)
}
